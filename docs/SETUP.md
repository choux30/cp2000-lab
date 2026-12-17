# CP2000 Lab setup and architecture

A Python reference implementation of a notice explainer with constrained retrieval-augmented generation (RAG). Compare a simple search baseline, a deterministic local planner and an optional OpenAI planner using the same fictional cases. Inspect which evidence each answer uses.

**Educational use only.** The lab has no IRS affiliation. It does not interpret real notices or offer individualized tax advice. Use only synthetic examples, even during development. No names, real amounts from casework, taxpayer identifiers, screenshots of correspondence or internal material belong here.

![The bank-interest practice case and its two cited explanations](explainer.png)

## Start on a Mac

Unzip the project and open Terminal. For a ZIP downloaded from GitHub, use the commands below. If the folder name or location differs, type `cd` followed by a space, drag the extracted folder into Terminal and press Return instead of the first command. GitHub browser uploads can lose the executable flag, so use `bash Start.command` to run the Mac launcher directly from Terminal.

```bash
cd ~/Downloads/cp2000-lab-main
python3 --version
python3 launch.py
```

Use [Python 3.12](https://www.python.org/downloads/macos/) for the full setup. The default launcher uses only the standard library and opens your browser. Keep Terminal open. The address is normally [127.0.0.1:8000](http://127.0.0.1:8000). If that port is busy, use the address printed in Terminal. Control+C stops the server. To choose another port, run `python3 launch.py --port 8010`.

**Start with S01.** The bank reports $500 and the return shows $300. The display subtracts the two amounts. Open **Inspect retrieval** to see why two different source passages answer the question. Try **Listen** with a local English voice or **Aa** for larger text. Compare S02 with S03, then open **Evaluations → S22** to see a second search. The [guided walkthrough](WALKTHROUGH.md) connects these examples to the three-week build.

## How an answer is produced

```mermaid
flowchart TD
  A[Case and question IDs] --> B{Supported request?}
  B -->|No| C[Decline or abstain]
  B -->|Yes| D[Rank reviewed cards]
  D --> E{Local or OpenAI planner}
  E -->|Search once| F[Add up to three cards]
  F --> E
  E -->|Answer| G{IDs and conditions valid?}
  E -->|Abstain| C
  G -->|No| C
  G -->|Yes| H[Render stored statements and IRS links]
```

1. The API accepts known case and follow-up IDs. Each follow-up reuses the same case facts. There is no upload or open-ended prompt.
2. The retriever scores word overlap with an inverse document frequency weight and a length adjustment. It returns up to five candidates. The search terms in `guidance.json` are ranking hints only.
3. The baseline takes the first match. The local planner recognizes question patterns and checks conditions. The OpenAI planner uses the Responses API to generate a structured plan over the retrieved statements. Both planners may request one more search.
4. Python rejects unseen, duplicate, conflicting or excessive IDs and checks selected factual conditions. The model cannot supply display text or URLs. The renderer attaches the stored statement, section and source. Valid citations alone cannot establish relevance.
5. The evaluator independently reads `expected.json`. The planner never receives the answer key. Scores compare card sets without requiring a specific order.

## Optional FastAPI and OpenAI setup

Stop the default server first. In the project directory, use Python 3.12 to create an isolated environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Visit [the app](http://127.0.0.1:8000). FastAPI starts in local mode. Check [health](http://127.0.0.1:8000/health), [an answer](http://127.0.0.1:8000/api/explain/S01), or [the OpenAPI schema](http://127.0.0.1:8000/openapi.json). The application serves its own assets and omits the external Swagger UI bundle.

**For paid mode**, stop that server. Check [API pricing](https://openai.com/api/pricing/) and your [project key](https://platform.openai.com/api-keys). Use the hidden prompt below in the default macOS zsh shell. Paste the key only at the prompt. Keep it out of code, chat, screenshots and commits.

```bash
read -s "OPENAI_API_KEY?Enter project key: "
export OPENAI_API_KEY
echo
DEMO_MODE=agent python -m uvicorn main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Reload the browser. **AI enabled** indicates the server has a key configured. It does not verify key validity. The initial explanation still uses rules. Select **Run with OpenAI** and confirm the request to try a model answer. The button to show the local answer returns to the original view. A new case or follow-up starts locally. After stopping the server, run `unset OPENAI_API_KEY` and `deactivate`.

- A live request sends fictional facts, the question, candidate texts and the turn number to OpenAI. The request sets `store: false`. The default model is `gpt-5.4-mini`. Override `OPENAI_MODEL` if you need a different Responses model with Structured Outputs. See the [model page](https://developers.openai.com/api/docs/models/gpt-5.4-mini) and [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs).
- Each uncached live example can use up to two requests. Successful web results are cached in memory by case and question. On a cache hit the trace displays the original request count and duration. The cache resets on restart. It is not a budget control.
- The Python API is built for loopback use. Keep it on your Mac. It has no authentication or account-level spending enforcement. The separate public browser demo contains no live model endpoint. The local launcher always stays offline even if your shell has a key.
- A 401 suggests checking credentials. For 429, check project quota and rate limits. For connection errors, verify your Python certificate setup and internet connection. Local mode remains available. There is no automatic paid retry.

## Reproduce the evaluation

```bash
python3 -m unittest -v
python3 evaluate.py --baseline
python3 evaluate.py
python3 evaluate.py --split challenge
python3 engine.py S22
```

The default evaluation and the browser’s **Evaluations** tab run locally. CLI reports go to `reports/`. The browser can save JSON reports and traces. For one **paid** evaluation, activate the environment, set the key and run `python evaluate.py --agent --case S01`. Dropping `--case S01` runs the full set, up to 48 requests for the current 24 eligible cases. The CLI bypasses the cache. Provider failures stop scoring.

| Example set | First hit only | Local rules | Required IDs found in first five |
|---|---:|---:|---:|
| Practice S01–S18 | 13/18 | 18/18 | 18/18 |
| Challenge S19–S30 | 7/12 | 12/12 | 12/13 |
| All | 20/30 | 30/30 | 30/31 |

| Check | First hit only | Local rules |
|---|---:|---:|
| Answerable cases matched exactly | 16/24 | 24/24 |
| Correct abstentions | 0/2 | 2/2 |
| Correct scope rejections | 4/4 | 4/4 |
| Intact citation metadata | 26/26 | 31/31 |
| Model calls | 0 | 0 |

See the [baseline results](baseline.json) and [local results](local.json). Both are measured offline. No live API score is claimed. The challenge set is separate from the practice menu, but was available during development. These fixed tests measure regressions, not performance on unseen questions or professional tax accuracy. Create an independent, unseen evaluation before claiming generalization.

**One failure worth studying.** S22 asks about disputing one item and the reply deadline. The phrase “response form” pushes an irrelevant missing-form card to the top. The deadline card misses the top five. The local planner requests another search for “date” and retrieves the missing evidence. In S10 the right answer is already in the first five, but the baseline chooses timing over delivery methods. The two failures occur at different stages.

## Evidence and limitations

The 20 curated paraphrases were checked against [Understanding your CP2000 series notice](https://www.irs.gov/individuals/understanding-your-cp2000-series-notice) and [IRS Topic 652](https://www.irs.gov/taxtopics/tc652) on December 16, 2026. The **Sources** tab identifies the relevant heading or passage for each. Opening a source requires internet access. There is no automatic update or individual IRS account lookup.

A reviewer should recheck the conditions, source headings and wording whenever guidance changes. The local rules know a narrow vocabulary. The model can choose a valid but irrelevant card. The score checks metadata against the local catalog and cannot detect a mistaken paraphrase in that catalog. A new case needs an independent answer key, a manual source check and a test.

## Repository notes

The included workflow runs the suite on macOS and Linux when enabled in a GitHub repository. No secrets are required. Keep generated reports private until reviewed. This is an AI-assisted reference implementation. When presenting your own work, distinguish what you implemented and tested from this example and document your changes.
