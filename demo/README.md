# Browser demo

[Open CP2000 Lab](https://cp2000-notice-lab.dyedtarragon512.chatgpt.site/). The public demo runs retrieval, evidence selection and scoring in the browser. It makes no paid model calls.

From the project root, run `python3 build_demo.py` to generate the static files in `dist/`. With Node.js installed, run `python3 verify_demo.py` to compare results against the Python implementation. The score key is visible in this educational demo. Changes to the source data require a rebuild.

See the [setup guide](../docs/SETUP.md) for the separate FastAPI and OpenAI integration.
