# AIVOA — AI-Powered Customer Complaint Management System

An AI-assisted **Customer Complaint Management** module for pharmaceutical
manufacturers of **API** (Active Pharmaceutical Ingredient) and **FDF**
(Finished Dosage Form) products, built for the AIVOA Round 1 Full Stack
Developer Assessment.

A complaint comes in (typed manually, or as an uploaded email/PDF), and a
**LangGraph agent** — backed by Groq's `gemma2-9b-it` — extracts structured
data from it, checks it for completeness, flags likely duplicates, classifies
its risk, suggests probable root causes, recommends CAPA actions, and writes
a QA-ready summary. All of that AI-generated context is shown next to the
raw complaint so a QA reviewer can act on it immediately.

---

## 1. Why this design (QMS context)

In a pharmaceutical Quality Management System, the **Complaint Handling**
process typically looks like:

```
Intake → Triage/Classification → Investigation → CAPA → Closure
```

This system automates the **Triage** step, which is normally the most
manual and inconsistent part of the process: a QA associate reads a raw
complaint, decides if it's missing information, checks whether it's already
been reported, judges how serious it is, and starts thinking about root
cause and CAPA. The AI agent does a first pass on all of that so the human
reviewer starts from an informed baseline rather than a blank raw-text
email.

## 2. Tech stack (per assignment requirements)

| Layer | Technology |
|---|---|
| Frontend | React + Redux Toolkit, Google **Inter** font |
| Backend | Python + **FastAPI** |
| AI Agent Framework | **LangGraph** |
| LLM | Groq — **`gemma2-9b-it`** (primary), `llama-3.3-70b-versatile` (fallback / reasoning-heavy steps) |
| Database | PostgreSQL (works with MySQL too — just change `DATABASE_URL`) |

## 3. Architecture

```
frontend (React/Redux)
   │  REST (fetch)
   ▼
FastAPI backend
   ├── /api/complaints           CRUD
   ├── /api/complaints/upload    file intake (PDF/text) → text extraction
   └── /api/complaints/{id}/analyze  → invokes the LangGraph agent
                                            │
                                            ▼
                              LangGraph StateGraph (Groq gemma2-9b-it)
             extract_complaint_data → completeness_check → duplicate_detection
                → risk_classification → root_cause_recommendation
                → capa_recommendation → summary_generation
                                            │
                                            ▼
                                 Postgres (complaints, attachments, ai_analysis)
```

### LangGraph workflow — one node per AI feature

Each node is a small, single-responsibility function operating on a shared
`ComplaintState` dict, which makes the agent easy to explain, test, and
extend (see `backend/app/agents/`):

1. **`extract_complaint_data`** — pulls `customer_name`, `product_name`,
   `product_type` (API/FDF), `batch_number`, `description` out of raw free
   text (email, transcript, PDF text).
2. **`completeness_check`** *(bonus: Complaint Completeness Checker)* —
   pure Python check against the required-field list; flags what's missing
   without needing another LLM call.
3. **`duplicate_detection`** *(bonus: Duplicate Complaint Detection)* — text
   similarity (difflib) against existing complaints, boosted when batch
   numbers match. Deliberately simple for this demo; swap in embeddings +
   a vector store for production scale.
4. **`risk_classification`** *(bonus: AI Risk Classification)* — LLM call
   classifying CRITICAL / MAJOR / MINOR with a one-line rationale, using
   QMS-style guidance in the prompt (patient safety impact vs. cosmetic
   issue).
5. **`root_cause_recommendation`** *(bonus: Root Cause Recommendation)* —
   uses the **fallback model** (`llama-3.3-70b-versatile`) since this needs
   more reasoning depth; returns 2–4 investigation categories.
6. **`capa_recommendation`** *(bonus: CAPA Recommendation)* — also uses the
   fallback model; suggests concrete corrective + preventive actions.
7. **`summary_generation`** *(bonus: Complaint Summary)* — QA-review-board
   style summary combining everything above.

All nodes are wired with `add_edge` in `backend/app/agents/graph.py` into a
single linear graph (`extract → complete → duplicate → risk → root cause →
CAPA → summary → END`). Even complaints missing required fields still flow
through the rest of the graph, so the reviewer sees full AI context while
they fill in the gaps — the completeness flag just changes the complaint's
`status` to `INCOMPLETE` rather than short-circuiting the graph.

**Model routing:** extraction, completeness-adjacent steps, and risk
classification use the mandatory `gemma2-9b-it` (fast, cheap, good for
structured short-output tasks). Root cause and CAPA — which need more
open-ended reasoning — use `llama-3.3-70b-versatile`. `invoke_with_fallback`
also auto-retries on the larger model if `gemma2-9b-it` errors, so a single
rate limit doesn't break the whole analysis.

### Data model

- **`Complaint`** — raw text + structured fields + status/risk
- **`Attachment`** — uploaded file + extracted text
- **`AIAnalysis`** — one row per complaint holding the full LangGraph output
  (so the frontend never has to re-run the agent just to render the page)

## 4. Project structure

```
aivoa-complaint-system/
├── backend/
│   ├── app/
│   │   ├── main.py            FastAPI app
│   │   ├── config.py          env-based settings
│   │   ├── database.py        SQLAlchemy engine/session
│   │   ├── models.py          Complaint / Attachment / AIAnalysis
│   │   ├── schemas.py         Pydantic request/response models
│   │   ├── seed_data.py       fabricated sample complaints
│   │   ├── routers/
│   │   │   └── complaints.py  REST endpoints incl. /analyze
│   │   └── agents/
│   │       ├── state.py       LangGraph state schema
│   │       ├── llm.py         Groq client + fallback logic
│   │       ├── nodes.py       one function per AI feature
│   │       └── graph.py       StateGraph wiring
│   ├── sample_documents/      fabricated complaint emails for demo upload
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx            routes + sidebar shell
│   │   ├── store/              Redux Toolkit store + complaintsSlice
│   │   ├── components/         ComplaintList, ComplaintDetail (AI panel),
│   │   │                       NewComplaintForm, UploadDocument, Badge
│   │   ├── api/client.js       fetch wrapper for the FastAPI backend
│   │   └── styles/index.css    Inter font, design tokens
│   └── package.json
├── docker-compose.yml          optional one-command local stack
└── README.md
```

## 5. Setup & run

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt

cp .env.example .env
# then edit .env:
#   GROQ_API_KEY=<your key from https://console.groq.com>
#   DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/aivoa_complaints
#   (or point at MySQL: mysql+pymysql://user:pass@host/db)

# make sure Postgres (or MySQL) is running and the DB exists, then:
python -m app.seed_data          # loads 3 fabricated sample complaints
uvicorn app.main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs` (FastAPI Swagger UI).

### Frontend

```bash
cd frontend
npm install
cp .env.example .env             # REACT_APP_API_BASE=http://localhost:8000
npm start
```

App runs at `http://localhost:3000`.

### Or with Docker Compose

```bash
cp backend/.env.example backend/.env   # set your GROQ_API_KEY first
docker compose up --build
```

### Trying it out

1. Open `http://localhost:3000` — you'll see the 3 seeded sample complaints.
2. Click a complaint → **Run AI Analysis** to trigger the LangGraph agent.
3. Or go to **Upload Document** and upload one of the files in
   `backend/sample_documents/` (fabricated emails — see that folder's
   README) to see the full intake → extraction → analysis flow end to end.
4. Or go to **New Complaint** and paste free-text complaint content
   directly.

## 6. What was verified while building this

- FastAPI app imports and all routes register correctly.
- `python -m app.seed_data` successfully creates tables and inserts sample
  data (tested against SQLite for a quick local smoke test; Postgres/MySQL
  use the same SQLAlchemy models unchanged).
- `GET /api/complaints` and `GET /api/health` tested live against a running
  `uvicorn` instance.
- The LangGraph graph (`build_graph()`) compiles successfully.
- `npm run build` compiles the React frontend with no errors.
- Live end-to-end AI analysis (`/analyze`) requires a real `GROQ_API_KEY` —
  the workflow logic, prompts, and JSON parsing are implemented and unit-
  testable, but weren't exercised against the live Groq API in this
  environment since no key was provided.

## 7. Notes on scope

- OCR for image attachments is intentionally a placeholder — the assignment
  explicitly says production-grade OCR/document parsing is not required.
- Duplicate detection uses simple text similarity rather than embeddings,
  which is enough to demonstrate the feature; a production version would
  use a vector index (e.g. pgvector) over complaint descriptions.
- Authentication/authorization was left out to keep the assessment focused
  on the required AI + full-stack workflow; would be a natural next step
  (role-based access for QA vs. reviewers vs. admins).
