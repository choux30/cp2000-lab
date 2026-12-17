# CP2000 Lab verification

Checked December 16, 2026 in Central time. Machine reports record UTC. The two reports contain a row for each case, including missing and extra evidence IDs.

[Public demo](https://cp2000-notice-lab.dyedtarragon512.chatgpt.site/) · [Local planner](local.json) · [First hit](baseline.json) · [Example screenshot](explainer.png)

## Acceptance checks

| Check | Observed |
|---|---|
| Python 3.12.16 on Linux, standard library only | 16 passed, 6 optional tests skipped |
| Python with FastAPI and HTTPX installed | All 22 tests passed, including simulated API responses |
| Browser engine against Python | 180 practice case and question combinations matched, including requests rejected before search |
| Score comparison | 60 rows matched across 30 cases and two methods |
| Public link | Loaded the bank-interest example without signing in |
| Follow-up | The question about unchanged tax returned one cited statement |
| Evaluations | Displayed 30/30 local and 20/30 baseline, with 30/31 first-pass retrieval and 31/31 citation coverage |
| S22 | Displayed a second search and both required IDs |
| Sources | Displayed 20 entries across two IRS pages |

The comparison ignores timing, UTC timestamps and ordering within the sets of missing and extra IDs. Ranking order, selected claims, sources and decisions are checked. Run the checks again with the commands in the README.

## Scope of the evidence

No live OpenAI request was made. The hosted browser demo uses local rules and synthetic data. The screenshot shows the Python version of the interface. The fixed regression cases were available during development. There was no independent accuracy study, real taxpayer testing or native Mac test.
