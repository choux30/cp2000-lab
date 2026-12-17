# Learn from the reference build

Keep this folder intact. Open your own project alongside it in PyCharm or a second editor window. Run the reference with `python3 launch.py --port 8010` to leave port 8000 available for your version. Run every command below from the reference project root in another Terminal tab.

## Week 1 · See the answer take shape

| Day | Open or run | What to look for |
|---|---|---|
| 1 | `python3 docs/day1_explainer.py` | The bank and return figures produce a difference of $200. Find the two keywords in the question. |
| 2 | `scenarios.json` and `expected.json` | Compare S01, S11 and S18. Each has a different expected status. |
| 3 | `guidance.json` | Check the conditions in `amend` and `no_amend` against the linked source. |
| 4 | `engine.py` | Follow `terms`, `rank` and `claim`. Explain why repeated words only count once. |
| 5 | `python3 evaluate.py --baseline` | Read the S01 row. Find the required card that the baseline left out. |

Day 1 uses a dictionary, a subtraction, a search function and a set comparison. Here is where those ideas reappear.

| Day 1 concept | Reference implementation |
|---|---|
| `notice` | The S01 entry in `scenarios.json`, loaded by `engine.load` |
| `difference` | The browser subtracts `reported` from `payer` in `web/app.js`. This is example arithmetic only. |
| `guidance` | Each entry in `guidance.json` stores a source key, section, statement and search hints. |
| `retrieve` | `engine.rank` returns the matching terms and weights. `engine.search` returns just the IDs. |
| Display loop | `engine.claim` attaches the source. The browser renders the returned claims. |
| `expected` | `evaluate.score` checks the decision, selected evidence set and citation details. |

Try these three commands. Predict the output before pressing Return.

```bash
python3 engine.py S01 --mode baseline
python3 engine.py S01
python3 engine.py S01 --followup impact
```

In the first run, check the difference between `retrieved` and `claims`. In the second, find both `match` and `proposal` in the claims. In the third, look for the same facts and a different question. The short Day 1 script uses one IRS page for both ideas. The full catalog uses Topic 652 for the payer comparison.

## Week 2 · Follow one request

| Day | Open or run | What to look for |
|---|---|---|
| 6 | `launch.py`, `main.py` and `service.py` | Both servers use the same engine. Only FastAPI exposes the optional live POST route. |
| 7 | `rules.py` and `planner.py` | Both planners return an action, IDs and a query. Look for places where a decision may fail. |
| 8 | `python3 engine.py S22` | Inspect both searches. Run a single paid case only if you want to compare the model. |
| 9 | `python3 -m unittest -v test_lab.Local` | Read the tests for missing and conflicting evidence and a second search request. |
| 10 | `python3 evaluate.py --case S10` | Compare with `python3 evaluate.py --case S10 --baseline`. Which step went wrong? |

For the S01 browser request, follow `GET /api/explain/S01` to `engine.explain`. The engine checks the scope, retrieves candidates, calls the chosen planner and validates its decision. A plan like the one below contains only IDs.

```json
{"action": "answer", "ids": ["match", "proposal"], "query": ""}
```

Python attaches the exact reviewed text. Change one ID in a **test** to an invented ID and predict the outcome. Run `python3 -m unittest test_lab.Local.test_invalid_evidence` to check. The live model cannot write its own tax guidance into the response.

## Week 3 · Test and explain your decisions

| Day | Exercise | Evidence to keep |
|---|---|---|
| 11 | Write new synthetic cases in your own project and freeze their expected IDs before tuning. | A dated answer key and a truly unseen set |
| 12 | Compare the baseline and planner and read the IRS section for each response. | Separate retrieval errors, selection errors and wording errors |
| 13 | Write a short project description and show one failure you fixed. | Screenshots using fictional data and a reproducible report |
| 14 | Run your build in a new environment. Keep the Python API on localhost. | Exact setup steps, health check and limitations |
| 15 | Demonstrate S01, S02, S03 and S22. | A 90-second explanation in your own words |

## A short demonstration

**0–20 seconds.** Open S01. Point to where $500 and $300 came from and what $200 represents. Show the two citations.

**20–45 seconds.** Switch between S02 and S03. Ask which fact changed and why the same page offers different instructions.

**45–70 seconds.** Choose Evaluations and click S22. Show the first five cards, then point to the second search. Identify the missing rule it recovered.

**70–90 seconds.** Open S18. Explain why an unreadable date cannot be inferred. End with one thing the test score cannot prove.

## Differences from the starter

The original 12 IDs stay in place. Scenarios now use named fields and explicit task categories. Expected answers include a status so missing information and out-of-scope requests can be scored separately. The evidence collection grew, so rankings and baseline results can change. Running `evaluate.py` now evaluates local rules by default. Add `--baseline` to measure the first hit only. The UI uses `/api/` routes and the schema is available at `/openapi.json` on FastAPI. No online services are required for the default exercises.
