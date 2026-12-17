"""Independent scoring. Compare a single-hit retriever, local rules and live plans."""
import argparse
import json
from datetime import datetime, timezone

from engine import CASES, CARDS, ROOT, DATA, claim, explain, load


def score(result, expected):
    actual = [c["id"] for c in result["claims"]]
    required = set(expected["ids"])
    cited = sum(c["id"] in CARDS and c == claim(c["id"]) and bool(c["section"])
                and c["url"].startswith("https://www.irs.gov/") for c in result["claims"])
    first = {h["id"] for h in next(iter(result["searches"]), [])}
    exact = (result["status"] == expected["status"] and set(actual) == required
             and len(actual) == len(required) == cited)
    return dict(id=result["case_id"], exact=exact, expected=expected, actual=actual,
                status=result["status"], cited=cited, first_hits=len(required & first),
                missing=sorted(required - set(actual)), extra=sorted(set(actual) - required),
                calls=result["calls"], searches=len(result["searches"]), ms=result["ms"])


def totals(rows):
    return {"cases": len(rows), "exact": sum(r["exact"] for r in rows),
            "needed": sum(len(r["expected"]["ids"]) for r in rows),
            "found": sum(r["first_hits"] for r in rows),
            "claims": sum(len(r["actual"]) for r in rows),
            "cited": sum(r["cited"] for r in rows),
            "calls": sum(r["calls"] for r in rows),
            **{key: [sum(r["exact"] for r in rows if r["expected"]["status"] == key),
                     sum(r["expected"]["status"] == key for r in rows)]
               for key in ("answered", "abstain", "out_of_scope")}}


def evaluate(mode="local", split="all", case=None):
    gold = load("expected.json")
    rows = []
    for key, example in CASES.items():
        if case and case != key:
            continue
        if split != "all" and example["split"] != split:
            continue
        result = explain(key, mode)
        row = score(result, gold[key])
        if mode != "baseline":
            row["trace"] = result
        rows.append(row)
    if not rows:
        raise ValueError("No cases match that selection.")
    report = dict(mode=mode, split=split, reviewed=DATA["reviewed"],
                  utc=datetime.now(timezone.utc).isoformat(), totals=totals(rows), rows=rows)
    if mode == "agent":
        from planner import MODEL
        report["model"] = MODEL
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--split", choices=["all", "practice", "challenge"], default="all")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--agent", action="store_true", help="Paid API calls, up to two per case")
    group.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    mode = "agent" if args.agent else "baseline" if args.baseline else "local"
    try:
        report = evaluate(mode, args.split, args.case)
    except Exception as exc:
        raise SystemExit(f"Run stopped. No score recorded. {exc}") from None
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / f"{mode}-{datetime.now():%Y%m%d-%H%M%S-%f}.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["totals"], indent=2))
    print("Misses:", [r["id"] for r in report["rows"] if not r["exact"]])
    print(path)
