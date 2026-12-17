"""Run this first with python3 docs/day1_explainer.py. No app imports."""
notice = {"bank_interest": 500, "return_interest": 300,
          "question": "Why is there a difference? Is this a bill?"}

difference = notice["bank_interest"] - notice["return_interest"]
print("Fictional CP2000")
print(f"Bank reported: ${notice['bank_interest']}")
print(f"Return shows: ${notice['return_interest']}")
print(f"Bank minus return: ${difference}")
print(notice["question"])

source = "https://www.irs.gov/individuals/understanding-your-cp2000-series-notice"
guidance = {
    "match": {
        "keywords": {"difference", "mismatch"},
        "text": "The IRS found a difference between payer information and the return.",
    },
    "proposal": {
        "keywords": {"bill", "owe"},
        "text": "A CP2000 proposes changes to a return. It is not a bill.",
    },
}


def retrieve(question):
    words = set(question.lower().replace("?", "").replace(".", "").split())
    matches = []
    for card_id, card in guidance.items():
        if words & card["keywords"]:
            matches.append(card_id)
    return matches


found = retrieve(notice["question"])
if not found:
    print("I couldn't find guidance for that question.")
for card_id in found:
    print()
    print(guidance[card_id]["text"])
    print(f"Source: IRS, Why you received this notice | {source}")

expected = {"match", "proposal"}
print("S01 retrieval:", "PASS" if set(found) == expected else "FAIL")
