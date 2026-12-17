# CP2000 Lab

[Open the public demo](https://cp2000-notice-lab.dyedtarragon512.chatgpt.site/) · [Run on a Mac](docs/SETUP.md) · [View the results](docs/verification.md)

**A notice explainer with source citations, a constrained OpenAI planner and a reproducible comparison of retrieval strategies.**

A fictional bank reports $500 of interest. The return shows $300. A reader asks why the IRS flagged the $200 difference and whether it is a bill. A search engine that returns one highly relevant paragraph can still leave half the question unanswered.

CP2000 Lab separates the arithmetic from the guidance. The interface shows the difference between the two fictional figures. The planner selects evidence for each part of the question. The reader can open the IRS page behind each statement and inspect what the search missed.

![Bank interest example with two source links and the retrieval inspector](docs/explainer.png)

## Try it

With Python 3.12 installed, run `python3 launch.py` from the project directory. The browser opens on S01. No API key or package installation is needed for this mode. On a Mac, `Start.command` also starts the app.

- **S01** shows why a question can need two sources. Open **Inspect retrieval**.
- **S02 and S03** change one condition. Compare which amendment guidance applies.
- **Evaluations → S22** shows the second search that recovers missing evidence.
- **S18** tests whether the system invents a calendar date when the example omits it.

The [setup guide](docs/SETUP.md) covers FastAPI, optional paid OpenAI requests and the evaluation commands. The [walkthrough](docs/WALKTHROUGH.md) follows a request through the code.

## Engineering decisions

The input is a menu of 18 fictional cases and nine follow-up questions. There is no document upload or free-text field. A scope check rejects requests to calculate liability, decide whether a filer should agree, or interpret another notice.

The retriever ranks 20 curated statements by shared terms, weighting rare words more heavily. It returns up to five results. A planner can answer, request one additional search of up to three results, or abstain. The application checks the proposed IDs against retrieved evidence and selected factual conditions. It then renders stored wording, headings and links. A model can still select an irrelevant statement, so the evaluation checks the entire set of IDs.

The browser demo executes the local rules in JavaScript. The Python version also supports an OpenAI planner through FastAPI. In that mode the model produces a structured decision and Python assembles the cited response. The browser demo has no API key or paid model endpoint.

## What the evaluation showed

| Fixed synthetic cases | First result only | Local planner |
|---|---:|---:|
| Answerable questions | 16/24 | 24/24 |
| Missing evidence | 0/2 | 2/2 |
| Outside scope | 4/4 | 4/4 |
| **Exact decisions** | **20/30** | **30/30** |

A decision scores one point only if its status, complete evidence set and citation metadata match the key. First-pass retrieval found 30 of 31 required IDs. The local planner returned 31 statements with intact source metadata. These results cover developer-visible regression cases. They do not measure live model quality, performance on unfamiliar wording or accuracy on real notices.

**Failure analysis.** S22 asks how to dispute one dividend and which deadline applies. The baseline selects a paragraph about a missing form, even though the example has one. The first search finds dispute guidance but misses the deadline. The local planner searches for “date” and recovers the second statement. In S10, the first search already contains the right result. Selecting a method of delivery instead of a timing instruction fixes that case without a second search.

[Baseline report](docs/baseline.json) · [Local report](docs/local.json) · [Test evidence](docs/verification.md)

## Reproduce the results

```bash
python3 -m unittest -v
python3 evaluate.py --baseline
python3 evaluate.py
python3 engine.py S22
```

Install `requirements.txt` to enable the six integration tests, which use simulated provider responses. With Node.js installed, run `python3 verify_demo.py` to build the browser version and compare its decisions and traces against Python. The built site is in `dist/`.

## Sources, scope and next test

The curated statements draw on [IRS CP2000 series guidance](https://www.irs.gov/individuals/understanding-your-cp2000-series-notice) and [IRS Topic 652](https://www.irs.gov/taxtopics/tc652), checked December 16, 2026. Sources require periodic review. This independent educational project has no IRS affiliation and provides no individualized tax advice.

This is an AI-assisted reference build. A useful next experiment is to freeze a new set of independently written synthetic questions, compare the live model with both offline systems and have a reviewer assess each answer against the source in context.
