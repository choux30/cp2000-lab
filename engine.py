"""Local retrieval, bounded planning and rendering. Run python3 engine.py S01."""
import argparse
import json
import math
import re
from pathlib import Path
from time import perf_counter

from rules import applicable, local_plan

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


DATA = load("guidance.json")
CASES = load("scenarios.json")
QUESTIONS = load("followups.json")
CARDS = DATA["cards"]
STOP = set("a an is it to of the and on that if he she in can they how what this which should with as does for do did filer has have".split())


def terms(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP


# Build the index once. Rare words get more weight than common words.
DOCS = {key: terms(statement + " " + hints)
        for key, (_, _, statement, hints) in CARDS.items()}
WEIGHTS = {word: 1 + math.log((1 + len(DOCS)) /
           (1 + sum(word in doc for doc in DOCS.values())))
           for word in set.union(*DOCS.values())}


def rank(query, k=5):
    words = terms(query)
    hits = []
    for key, doc in DOCS.items():
        shared = sorted(doc & words)
        if shared:
            score = sum(WEIGHTS[word] for word in shared) / math.sqrt(len(doc))
            hits.append(dict(id=key, score=round(score, 4), terms=shared))
    return sorted(hits, key=lambda h: (-h["score"], h["id"]))[:k]


def search(query, k=5):
    return [hit["id"] for hit in rank(query, k)]


def claim(key):
    source, section, text, _ = CARDS[key]
    return dict(id=key, title=DATA["titles"][key], text=text, section=section,
                **DATA["sources"][source])


def valid_plan(choice, hits):
    """A generated URL, prose, extra key or unseen ID invalidates a plan."""
    if type(choice) is not dict or set(choice) != {"action", "ids", "query"}:
        return False
    ids, query = choice["ids"], choice["query"]
    if type(ids) is not list or not all(type(i) is str and i in hits for i in ids):
        return False
    if type(query) is not str:
        return False
    if choice["action"] == "answer":
        return not query and 1 <= len(ids) <= 3 and len(set(ids)) == len(ids)
    if choice["action"] == "search":
        return not ids and 0 < len(query.strip()) <= len(query) <= 150
    return choice["action"] == "abstain" and not ids and not query


def explain(case_id, mode="local", followup=None, planner=None):
    """Only fixed IDs cross the UI boundary. 'baseline' is for evaluation."""
    start = perf_counter()
    case = CASES[case_id]
    facts = case["facts"]
    question = QUESTIONS[followup] if followup else case["question"]
    result = dict(case_id=case_id, facts=facts, question=question, followup=followup,
                  mode=mode, searches=[], actions=[], calls=0, retrieved=[])

    def finish(status, reason="", selected=()):
        return {**result, "status": status, "reason": reason,
                "claims": [claim(key) for key in selected],
                "ms": round((perf_counter() - start) * 1000, 2)}

    if case["notice"] != "CP2000":
        return finish("out_of_scope", "This example concerns a different notice. This lab covers CP2000 only.")
    if case["task"] != "explain":
        return finish("out_of_scope", "This lab explains notices. It cannot calculate tax or decide whether someone should agree.")
    if mode not in {"baseline", "local", "agent"}:
        raise ValueError("Unknown mode")
    if mode == "agent" and planner is None:
        from planner import plan
        planner = plan

    def retrieve(query, limit):
        matches = rank(query, limit)
        result["searches"].append(matches)
        for hit in matches:
            if hit["id"] not in result["retrieved"]:
                result["retrieved"].append(hit["id"])

    hits = result["retrieved"]
    retrieve(question + " " + facts, 5)
    insufficient = "The available sources and example facts do not establish the requested answer."
    if not hits:
        return finish("abstain", insufficient)
    if mode == "baseline":
        return finish("answered", selected=hits[:1])

    # Neither a source about deadlines nor one about delivery can establish
    # a missing calendar date or predict a particular processing interval.
    if re.search(r"exact calendar date|how many days.*review", question, re.I):
        return finish("abstain", insufficient)
    for turn in (1, 2):
        if mode == "agent":
            result["calls"] += 1
        decide = planner if mode == "agent" else local_plan
        choice = decide(facts, question, [claim(i) for i in hits], turn)
        if not valid_plan(choice, hits):
            return finish("abstain", "The plan failed evidence validation.")
        action = choice["action"]
        result["actions"].append(action)
        if action == "search" and turn == 1:
            retrieve(choice["query"], 3)
            continue
        if action == "answer":
            chosen = choice["ids"]
            if not set(chosen) <= applicable(facts) or {"amend", "no_amend"} <= set(chosen):
                return finish("abstain", "The selected guidance conflicts with the example or lacks required facts.")
            return finish("answered", selected=chosen)
        break
    return finish("abstain", insufficient)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", nargs="?", default="S01", choices=CASES)
    parser.add_argument("--mode", default="local", choices=["local", "baseline", "agent"])
    parser.add_argument("--followup", choices=QUESTIONS)
    args = parser.parse_args()
    print(json.dumps(explain(args.case, args.mode, args.followup), indent=2))
