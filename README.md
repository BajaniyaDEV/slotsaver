# SlotSaver

**AI-powered no-show prediction and waitlist filling for community clinics.**

SlotSaver helps clinic front-desk staff see which of tomorrow's appointments are likely to be missed, and explains why in plain words. For high-risk slots it drafts a reminder in the patient's own language and suggests a waitlist patient who could take a freed slot. Staff approve every action, and the risk score is used only to plan reminders, never to refuse or overbook care.

> AML 3303 Capstone, Fall 2026 · Team LazLearness · Theme 1: Healthcare access

## Demo

![Tomorrow's board](docs/screenshot-board.png)

3-minute demo video:[Watch SlotSaver Demo](https://youtu.be/p9JkZ39jGGU)

## Team

| Member | Role |
| --- | --- |
| Dev | Team lead and integration (repo, CI, README, workflow diagram) |
| Mahir | Frontend (React screens, approval flow, AI assistant chat UI) |
| Jatin | Backend and database (API, schema, scheduler, Slack) + RAG pipeline |
| Amal | Data and ML (cleaning, model, evaluation, SHAP) |
| Pratik | LLM agent (prompts, tools, reminder drafting, agent evaluation) |

## Workflow diagram

![SlotSaver workflow diagram](docs/workflow.svg)

The diagram marks the LLM step, the tools and the staff approval step.

## How to run

**Prerequisites:** Python 3.11+, Node.js 20+, Git. Docker is optional (only for PostgreSQL).

### 1. Clone and set up Python

```bash
git clone <repo-url> slotsaver
cd slotsaver
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Create your `.env`

```bash
# macOS / Linux
cp .env.example .env
# Windows
copy .env.example .env
```

Choose a database in `.env`:

- **PostgreSQL (default):** run `docker compose up -d` and keep the default `DATABASE_URL`.
- **No Docker:** change the line to `DATABASE_URL=sqlite:///./slotsaver.db`.

### 3. Load demo data and start the API

**Option A – real model scores** (needs the Kaggle dataset):

```bash
python data/download.py      # uses a Kaggle token, or follow the manual steps it prints
python -m ml.train
python -m backend.app.seed
python -m ml.score
uvicorn backend.app.main:app --reload
```

**Option B – quick start, no dataset** (placeholder scores):

```bash
python -m backend.app.seed --demo-scores
uvicorn backend.app.main:app --reload
```

The API runs at http://localhost:8000. Interactive docs: http://localhost:8000/docs. Health check: http://localhost:8000/health.

`/health` shows `"model": "loaded"` when the trained model exists, and Option B uses random placeholder scores (`model_version` `placeholder-v0`).

### 4. Start the frontend (second terminal)

```bash
cd frontend
cp .env.example .env      # Windows: copy .env.example .env
npm install
npm run dev
```

Open http://localhost:5173.

### 5. Run the tests

```bash
pytest -v
ruff check .
```

## API (so far)

| Method and path | Purpose |
| --- | --- |
| `GET /health` | API, database and model status (503 if the database is down) |
| `GET /appointments?date=YYYY-MM-DD&min_risk=0.4` | A day's appointments, highest risk first (defaults to tomorrow) |
| `GET /appointments/{id}` | One appointment with patient language, lead time and risk reasons |
| `GET /waitlist` | Open waitlist entries (optional `?status=waiting`) |
| `GET /waitlist/suggestions?appointment_id=` | Waitlist matches for a freed slot (same visit type) |
| `POST /actions` | Staff approve / reject (updates waitlist or reminder status) |
| `GET /reminders`, `POST /reminders` | List or create reminder drafts (LLM text filled by the agent later) |
| `POST /rag/query` | Policy RAG with sources and a no-match response |
| `POST /rag/reindex` | Rebuild the policy index after editing `data/policies/` |
| `POST /alerts/high-risk-digest` | Slack digest for tomorrow's high-risk board (dry-run if webhook is fake) |
| `GET /model` | Model card: version, threshold, test metrics (used by Model Insights) |

All errors return `{"error": "...", "detail": ...}` and are logged to `logs/app.log`.

## Project structure

```
backend/app/     FastAPI app: main.py, models.py, schemas.py, routers/, seed.py
frontend/        React + Vite + Tailwind
ml/              Training, evaluation, notebooks, saved model (Amal)
prompts/         Every LLM prompt as its own file, versioned (Pratik)
eval/            Agent test questions and runner (Pratik)
data/            Download and synthetic-data scripts, policy docs for RAG
tests/           pytest tests (run in GitHub Actions)
docs/            Workflow diagram and screenshots
```

## Data

**Training:** Kaggle ["Medical Appointment No Shows"](https://www.kaggle.com/datasets/joniarroba/noshowappointments), public, 110,527 appointments at clinics in Vitória, Brazil, from 29 April to 8 June 2016, with a 20% no-show rate. Put the CSV in `data/raw/` (`python data/download.py` fetches it if you have a Kaggle token, or tells you where to get it).

**App:** synthetic patients, appointments and waitlist from `backend/app/seed.py`, plus the policy documents in `data/policies/`. No real personal data anywhere.

**Cleaning** (`ml/features.py`): we dropped 11 rows: one with age −1, five with age 115 (probably a placeholder value), and five booked *after* the appointment day, parsed both dates as UTC, and turned `No-show` into 0/1. History features (earlier appointments and earlier no-shows) only count *earlier days*, so an appointment never sees its own outcome or the outcome of another visit on the same day.

**Not used as model inputs:** gender, `Scholarship` (welfare enrolment) and neighbourhood. We report results by group for these instead (see Evaluation). Alcoholism and handicap aren't in the app and are sensitive. `SMS_received` was left out because in this dataset SMS were only sent for appointments booked days ahead, so it mostly repeats lead time.

## Evaluation

### No-show model

We split by appointment date, not randomly: train on 29 Apr – 25 May (75,275 rows), validation on 30 May – 2 Jun (17,566), and test on 3–8 Jun (17,675). The test days were scored once, after the model and threshold were fixed. Full report: [`ml/reports/evaluation.md`](ml/reports/evaluation.md).

| Model | Split | ROC AUC | PR AUC | Precision | Recall | Flagged | Lift |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic regression (baseline) | train | 0.721 | 0.357 | 0.37 | 0.32 | 18% | 1.75× |
| Logistic regression (baseline) | test | 0.721 | 0.328 | 0.32 | 0.39 | 23% | 1.73× |
| **XGBoost** | train | 0.744 | 0.400 | 0.42 | 0.34 | 17% | 1.98× |
| **XGBoost** | test | **0.734** | **0.340** | **0.35** | **0.41** | 22% | **1.88×** |

Lift means how much more often a flagged appointment turns out to be a no-show than an average one (18.5% on test). XGBoost beats the baseline, but only a little: most of the signal is lead time, which a linear model already picks up. The small gap between train and test means it isn't overfitting much.

**Threshold: 0.35.** Maximising F1 or F2 flagged 45–65% of the day, because no-shows and attenders overlap a lot in this data. That's useless to a front desk. Instead we assumed staff can follow up on about one appointment in four, and picked the lowest threshold that flags at most 25% of validation appointments. On test this flags 22% of appointments and catches 41% of no-shows. Bands in the app: **high** ≥ 0.35, **medium** ≥ 0.20 (the average no-show rate), otherwise **low**.

![Confusion matrix](ml/reports/confusion_matrix.png)

**Error analysis.** Missed no-shows (1,929) are mostly people booked a few days ahead (median 5 days) with no earlier no-shows, and older (median age 44 vs 24 for the ones we caught). The model has very little to go on for them. False alarms (2,513) look almost exactly like the true positives: young, booked about three weeks ahead. The data has nothing else that separates the two (no distance, transport or reason for visit), so a reminder is a cheap way to handle that uncertainty.

**By group (test).** Gender is close: women flagged 22.1%, recall 0.42; men flagged 21.2%, recall 0.39. Welfare (scholarship) patients are flagged more often (27% vs 21%), and they also miss more appointments (20.5% vs 18.3%). The big gap is age: 18–39-year-olds are flagged 36% of the time and patients 65+ only 4.5%, so the model catches just 8% of older patients' no-shows. Because a flag only adds support (a reminder, a call), this means older patients get *less* extra help, not worse care. But staff shouldn't read "low" as "will definitely come".

### LLM agent

_To be completed by Pratik:_ agent test results (18 questions: answer accuracy, tool-choice accuracy, two worst failures and fixes).

## Explainability

### Risk scores

![SHAP summary](ml/reports/shap_summary.png)

Lead time dominates: same-day bookings almost always show up, and anything booked a week or more ahead pushes risk up. Next come age (younger means higher risk) and the patient's own record of earlier no-shows. Patients with many earlier visits that they attended are pushed *down*. Weekday, diabetes and hypertension barely matter.

Every score in the app comes with up to three reasons, built from that appointment's own SHAP values (`ml/predict.py`). Only factors that push risk *up* are shown, in plain words. Three test-day examples:

- **Caught no-show:** age 13, booked 29 days ahead, no earlier visits. Risk 0.37 (high). Reasons: *Booked 29 days ahead, Age 13.*
- **False alarm:** age 23, booked 22 days ahead, no earlier visits. Risk 0.44 (high). Reasons: *Booked 22 days ahead, Age 23, Tuesday appointment.* The patient came.
- **Missed no-show:** age 53, booked 48 days ahead, no earlier visits. Risk 0.27 (medium). Reasons: *Booked 48 days ahead, Tuesday appointment.* Age pulled the score below the threshold.

**Where these explanations could mislead.** A reason like "Age 23" describes the model, not the patient. It means young patients miss more often *in the training data*, and it says nothing about this person, so staff should never repeat it to the patient. The reasons are also about Brazil in 2016; lead time probably carries over to a Canadian clinic, but weekday and age effects may not. Finally, "Has diabetes" can show up as a reason even though diabetic patients miss slightly *less* on average. That comes from interactions inside the model, which is one more reason reasons should support a decision, not make it.

### Agent

_To be completed by Pratik and Jatin:_ how the UI shows sources, the tool the agent used and why.

## AI components

_To be completed by Pratik and Jatin:_ LLM and provider, list of prompt files, table of agent tools (name and one-line purpose).

## Known limits and next steps

- Risk scores in the current build are placeholders until the trained model is served.
- Patient sign-in is a demo (patient ID + date of birth, no password). Before real patient data, it would need a proper login; IDs are sequential.
- The trained model file is not stored in Git; run `python -m ml.train` after downloading the dataset.
- **Risk:** the model may flag disadvantaged patients more often. **Mitigation:** the score only triggers extra support, there is no overbooking feature, staff approve every action, and we report results by patient group.

## Credits

FastAPI, SQLAlchemy, Pydantic, React, Vite, Tailwind CSS. Dataset: Kaggle "Medical Appointment No Shows". AI tools used are listed in [AI_USE.md](AI_USE.md).
