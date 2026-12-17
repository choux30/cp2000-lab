"""Build a static, key-free demo using the Python search index and planner rules."""
import json
import shutil
from pathlib import Path

from engine import ROOT, CASES, DOCS, STOP, WEIGHTS, load
from rules import INTENTS, applicable
from service import catalog


def build():
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    data = dict(catalog=catalog(False), cases=CASES, intents=INTENTS,
                stop=sorted(STOP), weights=dict(sorted(WEIGHTS.items())),
                docs={key: sorted(words) for key, words in DOCS.items()},
                allowed={key: sorted(applicable(c["facts"])) for key, c in CASES.items()})
    (out / "index-data.js").write_text("globalThis.labIndex=" + json.dumps(data) + ";\n")
    # The evaluator alone reads the key. It is public in this educational demo.
    (out / "rubric.js").write_text("globalThis.labRubric=" + json.dumps(load("expected.json")) + ";\n")
    for name in ("style.css", "mark.svg"):
        shutil.copyfile(ROOT / "web" / name, out / name)
    shutil.copyfile(ROOT / "demo" / "browser.js", out / "browser.js")
    html = (ROOT / "web/index.html").read_text()
    html = html.replace('<script defer src="/app.js"></script>', '\n    '.join(
        f'<script defer src="./{name}.js"></script>'
        for name in ("index-data", "rubric", "browser", "app")))
    html = html.replace('="/', '="./')
    (out / "index.html").write_text(html)
    js = (ROOT / "web/app.js").read_text()
    start = js.index("async function request(")
    end = js.index("function citation(", start)
    js = js[:start] + "const request = globalThis.labRequest;\n" + js[end:]
    js = js.replace('"Offline"', '"Browser demo"')
    (out / "app.js").write_text(js)
    print("Built", out)


if __name__ == "__main__":
    build()
