"""Shared application services. Only IDs select content, never user prompts."""
import os
import threading
from functools import lru_cache

from engine import CASES, CARDS, QUESTIONS, DATA, ROOT, claim, explain
from evaluate import evaluate

WEB = ROOT / "web"
STATIC = {"/": "index.html", "/style.css": "style.css", "/app.js": "app.js",
          "/mark.svg": "mark.svg"}
LIVE = os.getenv("DEMO_MODE") == "agent" and bool(os.getenv("OPENAI_API_KEY"))
HEADERS = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
           "Cache-Control": "no-store", "X-Frame-Options": "DENY",
           "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"}
LOCK = threading.Lock()


def catalog(live=False):
    return dict(cases={i: c for i, c in CASES.items() if c["split"] == "practice"},
                questions=QUESTIONS, cards={key: claim(key) for key in CARDS},
                reviewed=DATA["reviewed"], live=live,
                model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini") if live else None)


def benchmarks(split):
    if split not in ("all", "practice", "challenge"):
        raise KeyError("Unknown split")
    return {m: evaluate(m, split) for m in ("baseline", "local")}


def validate(case, followup):
    if case not in CASES or CASES[case]["split"] != "practice":
        raise KeyError("Unknown example")
    if followup and followup not in QUESTIONS:
        raise KeyError("Unknown question")


def get_json(path, live=False):
    if path == "/health":
        return {"ok": True, "live_enabled": live}
    if path == "/api/catalog":
        return catalog(live)
    parts = path.strip("/").split("/")
    if len(parts) == 3 and parts[:2] == ["api", "evaluation"]:
        return benchmarks(parts[2])
    if len(parts) in (3, 4) and parts[:2] == ["api", "explain"]:
        key = parts[2]
        followup = parts[3] if len(parts) == 4 else None
        validate(key, followup)
        return explain(key, followup=followup)
    raise KeyError("Unknown path")


@lru_cache(maxsize=256)
def live_answer(case, followup):
    # Cache successful calls only. Exceptions propagate without being cached.
    return explain(case, "agent", followup)
