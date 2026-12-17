"""Cross-check the shipped browser engine with Python without calling a model."""
import json
import subprocess

from build_demo import build
from engine import CASES, QUESTIONS, ROOT, explain
from evaluate import evaluate

NODE = """
require('./dist/index-data.js');
require('./dist/rubric.js');
require('./dist/browser.js');
(async () => {
  let results = {};
  for (const key of Object.keys(labIndex.catalog.cases)) {
    for (const q of ['', ...Object.keys(labIndex.catalog.questions)]) {
      const path = key + (q ? '/' + q : '');
      results[path] = await labRequest('/api/explain/' + path);
    }
  }
  const scores = await labRequest('/api/evaluation/all');
  process.stdout.write(JSON.stringify({results,scores}));
})().catch(e => { console.error(e); process.exitCode = 1; });
"""


def clean(record):
    # Missing and extra IDs are sets. Preserve the order of retrieval and claims.
    return {k: sorted(v) if k in ("missing", "extra") else v
            for k, v in record.items() if k not in ("ms", "utc")}


def check():
    build()
    output = json.loads(subprocess.check_output(["node", "-e", NODE], cwd=ROOT))
    checked = 0
    for key, case in CASES.items():
        if case["split"] != "practice":
            continue
        for question in [None, *QUESTIONS]:
            path = key + ("/" + question if question else "")
            py_answer = explain(key, followup=question)
            if clean(py_answer) != clean(output["results"][path]):
                raise ValueError(f"Browser mismatch for {path}")
            checked += 1
    for mode in ("baseline", "local"):
        py_report = evaluate(mode)
        js_report = output["scores"][mode]
        if js_report["totals"] != py_report["totals"]:
            raise ValueError("Different totals for " + mode)
        for p, j in zip(py_report["rows"], js_report["rows"], strict=True):
            if clean(p.pop("trace", {})) != clean(j.pop("trace", {})) or clean(p) != clean(j):
                raise ValueError("Different scores or traces for " + p["id"])
        print(mode, py_report["totals"])
    print(f"PASS: {checked} case and question combinations and {len(CASES)*2} scored rows agree.")


if __name__ == "__main__":
    check()
