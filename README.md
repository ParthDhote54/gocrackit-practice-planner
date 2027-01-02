# GoCrackIt post-interview practice planner

**[Open the live application](https://gocrackit-practice-planner.parth-engineering-portfolio.workers.dev)** · [One-page assignment PDF](output/pdf/gocrackit-practice-planner.pdf)

No login, installation, or API key is required to try the deployed demo.

Designed for mid-career professionals (3–15 years of experience) pursuing PM career growth or a career transition, the planner gives busy mentees one prioritized next exercise instead of another list of broad feedback. It turns a PM mock interview and its mentor review into a time-boxed, evidence-grounded action with measurable completion criteria. Select an interview, review the priority and evidence, follow the steps, and mark the exercise complete. The public demo shows the mentor’s original rating labels and source locations without redistributing verbatim dialogue; supporting excerpts stay in the authorized local catalog.

## Run the demo

Use Python 3.11+ and Node.js 22.12+ or 24. The bundled sample is ready to run.

In a terminal at the repository root, create a Python virtual environment and activate it. Use `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash.

```sh
python -m venv .venv
# Activate the environment, then run:
python -m pip install -r requirements.txt
python -m uvicorn server.app:app --host 127.0.0.1 --port 8000
```

In a second terminal, start the frontend.

```sh
cd frontend
npm ci
npm run dev
```

Open [the practice workspace](http://127.0.0.1:5173). For a 60–90 second walkthrough, start exercise 1, open its two evidence references (excerpts are displayed only with an authorized local catalog), mark it complete, then switch to interviews 2 and 3 to compare the exercises. Returning to interview 1 should show its completion.

## Data and recommendation path

1. Pandas reads the two relevant tabs and joins `Mock Interview ID` to `appointment_id` as strings. Headers and IDs are normalized, worksheet positions are retained, identical retained records are merged, and conflicting duplicates quarantine the affected source for that ID.
2. The transcript parser extracts explicitly labeled speaker turns. Each sample rule requires a unique written action and a unique verbatim mentor turn from the same interview. Missing, ambiguous, or conflicting evidence withholds the recommendation. Candidate statements and ambiguous speaker labels cannot support an exercise.
3. Pydantic validates the session and evidence contracts. FastAPI serves the structured sample with cache prevention. The Vite proxy keeps the frontend on a single origin. The app offers React and TypeScript components styled with Tailwind and locally themed shadcn/ui primitives.

The exercises are suggestions composed for the sample. Their timing, instructions, and completion criteria are product decisions. The evidence quotes and ordinal rating labels come from the source. Ratings remain categorical and missing values remain null.

[Evidence table](data/evidence.csv) contains one row per validated source location, with the original session ID, worksheet, cell, and transcript line. [Structured plans](data/practice-plans.json) also contain instructions, criteria, and ratings. The line number is one-based within the transcript cell, including blank lines. Both tracked files omit original wording. The corresponding files under `data/private/` are for authorized local review.

To regenerate the sample, use the ignored local worksheet-values export or the original workbook supplied directly by GoCrackIt through authorized access. The workbook URL and verbatim transcript/feedback excerpts are intentionally not published here. If using an XLSX export, do not resave it in Excel. Some transcript cells exceed Excel’s normal text length limit, so a resaved workbook can lose evidence.

```sh
python -m server.prepare data/private/source.json
python -m server.prepare data/private/source.json --omit-excerpts
```

Either command also accepts the original XLSX. The first command writes the full catalog under `data/private/`. The second regenerates the tracked, publication-safe catalog. Restart the API after regenerating. The server prefers the local catalog when available. Set `GOCRACKIT_CATALOG` to the excerpt-free `data/practice-plans.json` for production.

## Production build

Cloudflare serves the Vite build as static assets and routes `/api/*` to the FastAPI Worker. The manual **Build Cloudflare release bundle** workflow builds the selected commit on Linux and packages only the publication catalog, compiled assets, Worker code, and Python runtime dependencies. In the extracted bundle, run `wrangler deploy --var "APP_REVISION:<commit-sha>"` with the authenticated Cloudflare CLI. The API includes the deployed SHA in the `X-App-Revision` header.

## Sample finding and pilot

**Observed:** All three written reviews recommend practice, and their paired transcript evidence supports three distinct starting actions. Interview 1 supports recording and revising a PM answer. Interview 2 supports a customer-first case. Interview 3 supports a STAR failure story. GoCrackIt could offer a consistent practice prompt while personalizing the exercise.

**Hypothesis:** A single, evidence-grounded exercise could help more mid-career PM mentees preparing for growth or transition act on feedback within seven days. The sample establishes feasibility for these three sessions. Completion, engagement, and mentor-rated improvement have yet to be measured with customers.

| Pilot decision | Design |
| --- | --- |
| Assignment | Randomize eligible PM mentees when their mentor feedback is published. Baseline receives existing feedback and a completion check for one mentor-designated practice action. Treatment receives the planner and the same check. Keep reminder timing and channels identical. |
| Primary metric | Percentage of assigned mentees who mark one recommended action complete within 168 hours of feedback publication. Use all assigned mentees as the denominator. Completion is self-reported in both arms. |
| Secondary metrics | Exercise activation after publication, time to first recorded practice start with non-starts censored at seven days, and changes in original mentor rating categories for the same competency where a repeat session exists. |
| Events | Capture assignment, feedback publication, exercise shown, evidence opened, practice started, practice completed, completion undone, and repeat-session rating if available. Store a pseudonymous mentee ID, session ID, treatment arm, exercise version, and UTC timestamp. |
| Confounders | Stratify by mentor and interview experience where feasible. Keep reminders fixed. Track missing feedback, different mentor rating styles, schedule differences, repeat-session selection, and self-reporting bias. |
| Decision | Agree on sample size and a practical minimum effect before the pilot. For example, expand if the increase is at least five percentage points, the confidence interval excludes zero, and evidence quality and mentor workload are acceptable. Revise if starts improve but completions stall. Stop if a sufficiently powered result rules out a useful lift or evidence review reveals recurring harmful misattribution. |

The demo records show, start, complete, and undo events under `gocrackit.practice-events.v1` in browser storage. These events are local demonstration data. Exercise completion does not verify performance, and progress does not sync across devices.

## Verification

```sh
python -m unittest discover -s tests -v
cd frontend
npm run build
npx playwright install chromium
npm test
```

The browser tests can also use installed Edge. Set `GOCRACKIT_BROWSER_CHANNEL` to `msedge` before `npm test`. Set `GOCRACKIT_BASE_URL` to test an existing production deployment. Otherwise the runner starts both local services when needed. The pipeline tests include exact excerpt and cell checks against the ignored original worksheet-values export when available.

Verified on the supplied sample: seven Python tests, four browser tests in Edge, and a successful Vite build. Rebuilding from the original XLSX produced byte-identical CSV and JSON outputs. The assignment PDF was rendered and checked at one page.

## Production path and limits

Integrate with existing interview and mentor-review IDs, add consent and role-based access, and set transcript retention limits. Expand extraction only after evaluating a labeled, representative set of mentor turns. Store versioned recommendations and source provenance. Give mentors an approval and correction workflow, connect instrumented practice outcomes to repeat-session assessments, and regression-test attribution and evidence grounding before rollout. The current slice uses three sample-specific rules and may abstain from new phrasing.

## Submission checklist

- [One-page assignment PDF](output/pdf/gocrackit-practice-planner.pdf) covers Parts A, B, and C.
- [Tabular evidence output](data/evidence.csv) and [validated plans](data/practice-plans.json) support the technical result.
- The [live demo](https://gocrackit-practice-planner.parth-engineering-portfolio.workers.dev) demonstrates session selection, evidence references, practice instructions, and self-reported completion.
- The product direction was candidate-approved. Implementation and the report draft were AI-assisted. Verify the finding and interpretation before submitting the PDF.

The recorded implementation and verification window ran from 18:20:28 to 18:39:17 UTC, about 19 minutes. Discovery occurred in the earlier turn. The employer’s assignment timer was not independently observed.
