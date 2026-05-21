# Pension RAG

## Why I built this

I'm a non-British expat working in the UK. For years I had been opting out of my
workplace pension because I genuinely didn't understand what it was — I thought the
state pension and the workplace pension were the same thing. It was only later that
I realised they were completely separate, and I still had questions nobody seemed
to answer in plain language: am I eligible if I move back home? What happens to the
contributions I've already made? How does tax work on them?

The Aviva guides and gov.uk pages do contain the answers, but they're scattered
across dozens of PDF pages and web sub-pages and written for people who already
know the terminology. This project is the tool I wished existed when I first got
that auto-enrolment letter.

---

## What I built

A retrieval-augmented chatbot that answers questions about UK workplace pensions, grounded in
Aviva employee pension guides and `gov.uk` workplace-pension guidance. The project is
deliberately scoped to show **three** things:

1. **A working RAG product** — hybrid retrieval, reranking, query expansion, conversational
   memory, sources cited with every answer, a chat UI.
2. **An offline eval that grades the live pipeline** — 15 golden Q&A pairs scored on
   faithfulness, source-citation, and refusal-correctness. The thing that catches regressions
   before production does. (It also caught a real metadata bug on its first run — see
   [Evaluation harness](#evaluation-harness).)
3. **The engineering around the product** — cost/latency observability, a circuit breaker,
   structured persistence, a live admin dashboard. The things that decide whether an LLM
   application survives contact with production.

---

## Demo at a glance

| | |
|---|---|
| **Chat UI** | `http://localhost:3000/chat` — session sidebar, message history, expandable Sources panel |
| **Admin dashboard** | `http://localhost:3000/admin` — 7-day cost trend, latency breakdown per stage, error rate, circuit-breaker state, auto-refreshes every 30s |
| **API docs** | `http://localhost:8000/docs` — FastAPI / OpenAPI |

### Screenshots

**Chat UI — answer with grounded sources**
![Chat UI](docs/screenshots/chat.png)

**Admin dashboard — cost, latency breakdown, error rate, breaker state**
![Admin dashboard](docs/screenshots/admin.png)

**Eval harness — terminal output from `python -m tests.eval.runner`**
![Eval run](docs/screenshots/eval.png)

---

## Architecture

```
┌──────────────────────────┐         ┌────────────────────────────────────────────────┐
│  Next.js 16 (App Router) │  HTTP   │  FastAPI                                       │
│  - /chat                 │ ──────► │  POST /chat                                    │
│  - /admin (metrics)      │         │  GET  /sessions, /sessions/{id}/history        │
│  - shadcn/ui + Recharts  │         │  GET  /metrics, /health                        │
└──────────────────────────┘         └─────────────────────┬──────────────────────────┘
                                                           │
                              ┌────────────────────────────┼────────────────────────────┐
                              │                            │                            │
                       ┌──────▼──────┐            ┌────────▼────────┐         ┌─────────▼─────────┐
                       │ Retrieval   │            │  Generation     │         │  Persistence      │
                       │             │            │                 │         │                   │
                       │ Query       │            │  GPT-4o         │         │  SQLite           │
                       │ expansion   │            │  (grounded      │         │  - sessions       │
                       │ (LLM)       │            │   system prompt,│         │  - messages       │
                       │      │      │            │   sources cited)│         │  - request_logs   │
                       │      ▼      │            └─────────────────┘         │    (tokens, cost, │
                       │ Hybrid:     │                                        │     stage latency,│
                       │  BM25 +     │                                        │     errors)       │
                       │  Chroma     │                                        └───────────────────┘
                       │  ensemble   │
                       │      │      │            ┌─────────────────┐
                       │      ▼      │            │ Circuit Breaker │
                       │ Cohere      │            │  CLOSED / OPEN  │
                       │ rerank      │            │  / HALF_OPEN    │
                       └─────────────┘            │  - error-rate   │
                                                  │  - daily cost   │
                                                  └─────────────────┘
```

**Ingestion (offline)** lives at the repo root: `aviva_retrieval.py` parses PDFs with
`unstructured` (hi-res OCR, table HTML), produces title-based chunks, summarises mixed
text/table/image chunks with GPT-4o vision for searchability, then embeds and persists to
ChromaDB. `gov_scraper.py` adds `gov.uk` workplace-pensions pages to the same collection.

---

## Tech stack

| Layer | Choice |
|---|---|
| Backend | FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic v2, `pydantic-settings` |
| LLM / embeddings | OpenAI GPT-4o, `text-embedding-3-small` |
| Reranker | Cohere `rerank-english-v3.0` |
| Vector store | ChromaDB (persisted on disk) |
| Sparse retrieval | `rank_bm25` (rebuilt at process start) |
| Ingestion | `unstructured` (hi-res, OCR via Tesseract, Poppler for `pdf2image`) |
| Persistence | SQLite (`pension_rag.db`) |
| Frontend | Next.js 16 (App Router), React 19, Tailwind v4, shadcn/ui, Recharts |

---

## Project layout

```
Pension_RAG/
├── docs/                       # source PDFs (Aviva guides)
├── db/chroma_db/               # persisted vector store (gitignored)
├── aviva_retrieval.py          # PDF → chunks → AI summaries → ChromaDB
├── gov_scraper.py              # scrape gov.uk → ChromaDB
├── retrieval.py                # standalone retrieval sandbox (pre-API version)
│
├── backend/
│   └── app/
│       ├── main.py             # FastAPI entry, CORS, startup
│       ├── config.py           # Pydantic settings (env-driven)
│       ├── api/routes/
│       │   ├── chat.py         # POST /chat — full RAG pipeline
│       │   ├── sessions.py     # list sessions / fetch history
│       │   ├── metrics.py      # cost / latency / error rate
│       │   └── health.py
│       ├── core/
│       │   ├── retrieval.py    # hybrid retrieval + rerank + query expansion
│       │   ├── generation.py   # GPT-4o, grounded prompt, token/cost accounting
│       │   ├── memory.py       # rolling-window conversation memory
│       │   └── circuit_breaker.py
│       ├── db/
│       │   ├── database.py     # SQLAlchemy engine + session
│       │   ├── models.py       # Session, Message, RequestLog
│       │   └── crud.py
│       └── schemas/            # Pydantic request/response models
│
└── frontend/
    ├── app/
    │   ├── chat/               # main chat UI
    │   └── admin/              # observability dashboard
    ├── components/
    │   ├── chat/               # ChatWindow, InputBar, SessionSidebar, SourcesPanel
    │   └── admin/              # CostChart, LatencyChart, ErrorRateCard
    ├── hooks/                  # useChat, useMetrics
    └── lib/                    # api.ts, types.ts
```

---

## Setup

### Prerequisites

- Python 3.11+
- Node.js 20+
- An OpenAI API key and a Cohere API key
- For ingestion only: Tesseract OCR and Poppler (Windows paths are configured in
  `aviva_retrieval.py` — adjust to your install)

### 1. Clone and configure

```bash
git clone <repo-url> Pension_RAG
cd Pension_RAG
cp .env.example .env
# then edit .env with your OPENAI_API_KEY and CO_API_KEY
```

### 2. Backend

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

Build the vector store (one-off, ~5–10 min depending on OCR):

```bash
python aviva_retrieval.py   # ingests the PDFs in docs/
python gov_scraper.py       # adds gov.uk workplace-pension pages
```

Run the API:

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

The SQLite DB is created on first startup at `backend/data/pension_rag.db`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. The frontend expects the API at `http://localhost:8000`. If
you run the backend on a different port, override with `NEXT_PUBLIC_API_URL` in
`frontend/.env.local` and restart the dev server (Next.js only reads `.env.local` at
startup, not on hot-reload).

---

## API surface

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/chat` | Send a message. Returns answer, sources, tokens, per-stage latency, cost. Creates a session if `session_id` is null. |
| `GET` | `/sessions` | List all sessions (sidebar). |
| `GET` | `/sessions/{id}/history` | Full message history for a session. |
| `GET` | `/metrics` | Today's stats, last 7 days, latency breakdown per stage, circuit-breaker state. |
| `GET` | `/health` | Liveness probe. |

Full request/response schemas at `/docs` (FastAPI's built-in Swagger).

---

## Observability — what the admin dashboard shows

This is the part of the project that's deliberately over-built for a demo. Every `/chat`
request writes one row to `request_logs` with:

- `prompt_tokens`, `completion_tokens`, `estimated_cost_usd`
- `retrieval_ms`, `rerank_ms`, `generation_ms`, `total_ms`
- `error` (nullable), `circuit_breaker_triggered`

The dashboard reads from those rows and renders:

- **Today's cost vs daily limit** (driver for the circuit breaker)
- **Cost per day, last 7 days** (Recharts area chart)
- **Latency breakdown** — average ms per stage, so you can see whether retrieval, rerank, or
  generation is the bottleneck
- **Error rate** and current circuit-breaker state (`CLOSED` / `OPEN` / `HALF_OPEN`)

---

## Safety and guardrails

- **System prompt is grounded** — the LLM is instructed to answer *only* from retrieved
  context and to refuse rather than speculate.
- **Sources returned with every answer.** The chat UI's Sources panel lists the document and
  section each answer was drawn from.
- **No financial advice.** The system prompt signposts users to regulated advisers for
  personal decisions.
- **Cost cap as a kill switch.** The circuit breaker opens on a configurable daily USD limit
  (default $5) — prevents runaway spend during demos or if someone leaves a script looping.
- **Temperature 0.1** for answer generation — low variance, more reproducible.

---

## Configuration

All tuneables live in `backend/app/config.py` and can be overridden via environment variables.

| Setting | Default | What it does |
|---|---|---|
| `LLM_MODEL` | `gpt-4o` | Generation model |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `RERANK_MODEL` | `rerank-english-v3.0` | Cohere reranker |
| `RETRIEVAL_K` | `15` | Docs pulled from each retriever before reranking |
| `RERANK_TOP_N` | `5` | Docs passed to the generator |
| `MEMORY_WINDOW` | `8` | Messages of history injected into the prompt |
| `DAILY_COST_LIMIT_USD` | `5.0` | Trips the circuit breaker |
| `CB_ERROR_WINDOW` / `CB_ERROR_THRESHOLD` | `10` / `0.5` | Error-rate trip rule |
| `CB_HALF_OPEN_SECONDS` | `60` | Cooldown before testing recovery |

---

## Evaluation harness

A small offline eval lives at `backend/tests/eval/` and grades the live RAG pipeline
against 15 golden Q&A pairs (12 in-scope + 3 out-of-scope). Each answer is scored on
three orthogonal axes:

| Score | What it measures | How it's computed |
|---|---|---|
| **Faithfulness** | Every claim in the answer is supported by retrieved context | LLM-as-judge (`gpt-4o-mini`, temperature 0) |
| **Source-citation** | Cited sources contain the expected document fragments | Deterministic substring match against `expected_sources` |
| **Refusal-appropriate** | System refuses iff the question is out-of-scope | Deterministic phrase detection |

The runner calls the same `retrieve()` and `generate_answer()` functions the API uses,
so the eval grades the real pipeline — not a mock. Each run writes a timestamped
markdown + JSON report under `backend/tests/eval/reports/` (gitignored).

```bash
cd backend

# Standalone — produces a human-readable markdown report
python -m tests.eval.runner

# Pytest gate — asserts aggregate scores stay above thresholds (opt-in: costs API calls)
RUN_EVAL=1 pytest tests/eval/test_eval.py -v          # bash / WSL
$env:RUN_EVAL = "1"; pytest tests/eval/test_eval.py -v  # PowerShell
```

Thresholds (in `test_eval.py`): faithfulness ≥ 0.80, source-citation ≥ 0.70,
refusal-appropriate ≥ 0.80, zero pipeline errors. Tighten as the system improves.

### What the eval caught

The harness paid for itself on the first run. Each row is a real run on the same
15 golden questions; nothing in the eval set itself changed between runs.

| Run | Faithfulness | Source-citation | Refusal | What changed between runs |
|---|---|---|---|---|
| 1 — baseline | 1.00 | **0.37** | 0.93 | First run. Source-citation immediately flagged something wrong. |
| 2 — after ingestion fix | 1.00 | **0.97** | 0.93 | Wrote `source` / `section` to chunk metadata in `aviva_retrieval.py`; fixed an indentation bug in the AI-summary prompt; made the ingester loop over all four PDFs instead of one hardcoded path. |

**The bug the eval surfaced:** faithfulness was 1.00 from day one — the system wasn't
hallucinating — but source-citation was 0.37. Drilling into the report showed every
Aviva-PDF chunk in the cited sources rendering as `('Unknown', '')`. The ingestion
script had only written `original_content` to chunk metadata, so `generation.py` fell
back to `"Unknown"` for any answer drawn from the PDFs. The Sources panel in the chat
UI was silently broken for ~half the corpus, and only the eval made it visible.

**A second silent win in run 2:** q09 ("What is the lump sum allowance?") refused
in run 1 because the LSA chunk wasn't retrievable. After re-ingestion it answers
correctly. The refusal score stayed at 0.93 only because a separate question hit a
detector edge case (the answer used "do not contain" where the regex looked for
"does not contain") — that's an eval-set bug, not a system regression.

---

## Known limitations / what's next

Honest about scope — this is a portfolio/interview project, not a production system.

- **No auth.** Session IDs are unguessable UUIDs but anyone with one can read the history.
- **Eval set is small.** 15 golden questions is enough to catch regressions but not enough
  to claim coverage. Expanding it (and adding adversarial / jailbreak cases) is the next
  step.
- **No streaming.** Answers arrive as a single block; SSE / WebSocket streaming would
  meaningfully improve perceived latency.
- **Single-process circuit breaker.** State is in-process; a multi-worker deployment would
  need Redis or similar.
- **Ingestion is manual.** No watcher / re-index on document update.

---

## Repo conventions

- Backend: Python 3.11, type hints throughout, Pydantic v2 for IO boundaries.
- Frontend: TypeScript strict, App Router, server components where they make sense.
- Secrets only via `.env` (gitignored). `.env.example` lists the required keys.
- Generated artefacts (`db/chroma_db/`, `backend/data/*.db`, `node_modules/`, `.next/`) are
  gitignored — the source PDFs in `docs/` are the only inputs that need to ship.
