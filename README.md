# RAG HR Assistant

A **learning project**: build a Retrieval-Augmented Generation (RAG) assistant that answers questions about a fictional company's HR documents (PDFs and Excel files), going from raw data exploration all the way to a production-ready application.

> **Current stage: phases 0 to 9 done** (everything except production deployment, phase 10). The pipeline parses, chunks, embeds and loads the documents into PostgreSQL + pgvector, answers questions with citations, is scored by an evaluation set (`docs/EVALUATION.md`), and is served by a secured FastAPI API. A small Streamlit chat screen for manual testing is in `src/hr_assistant/ui/`. Quick start: [docs/SETUP.md](docs/SETUP.md).

---

## 1. Purpose

Goals:

1. **Learn RAG end to end**: parsing, chunking, embeddings, vector search, answer generation, evaluation, serving, operating.
2. **Build something real**: an HR assistant that answers questions such as *"How many vacation days do new employees get?"* with **citations** to the source documents.
3. **Practice good engineering**: tests, evaluation, monitoring, security, deployment.

Non-goals (for now): a front-end UI, multi-tenant support, real employee data, fine-tuning models.

## 2. The data

The data comes from an open-source project of fictional HR documents. It lives in [`knowledge_base/`](knowledge_base/) (read-only source of truth):

| Folder | Files |
|---|---|
| `compensation_benefits/` | `04_compensation_and_benefits.pdf`, `06_headcount_salary_report_2024.xlsx` |
| `onboarding_people_ops/` | `01_employee_handbook.pdf`, `03_onboarding_guide.pdf` |
| `performance_management/` | `02_performance_review_guide.pdf`, `07_performance_dashboard_2024.xlsx` |
| `recruitment_talent/` | `05_recruitment_and_hiring_policy.pdf` |

5 PDFs (prose policies) and 2 spreadsheets (tabular numbers). They need **different handling**, which is one of the main lessons of the project. See [docs/DATA_OVERVIEW.md](docs/DATA_OVERVIEW.md).

## 3. Planned architecture (summary)

```
 knowledge_base/ (PDF, XLSX)
        │
        ▼
 [Parse] → [Clean] → [Chunk + metadata] → [Embed via OpenRouter]
                                                  │
                                                  ▼
                                   PostgreSQL + pgvector  (vector store)
                                                  ▲
 User question → FastAPI → [Retrieve top-k chunks]┘
                               │
                               ▼
              [LangChain prompt + LLM via OpenRouter]
                               │
                               ▼
                 Answer + citations (JSON response)
```

There are two flows: an **offline ingestion pipeline** (run when documents change) and an **online query path** (run on every question). Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## 4. Planned technology stack

| Concern | Choice |
|---|---|
| Language | Python 3.11+ |
| RAG orchestration | LangChain |
| API | FastAPI (+ Uvicorn) |
| Vector store | PostgreSQL + pgvector |
| LLM & embeddings | OpenRouter API |
| Testing / quality | pytest, Ruff |
| Packaging / deploy | Docker, docker-compose, CI |

Exact libraries and model names are decided later, each recorded in [docs/DECISIONS.md](docs/DECISIONS.md).

## 5. Prerequisites

To follow along you will need:

- Python 3.11 or newer
- Git
- Docker Desktop (for PostgreSQL + pgvector, from phase 5)
- An OpenRouter account and API key (from phase 4)
- A code editor (VS Code recommended) and optionally Jupyter
- Basic Python knowledge; no prior RAG knowledge needed

Setup steps are in [docs/SETUP.md](docs/SETUP.md) (to be completed as the project progresses). Secrets go in a local `.env` file (template: [`.env.example`](.env.example)), never in git.

## 6. Running the application

The application has two parts you start yourself: the **backend** (the FastAPI service that does all the work) and, optionally, the **frontend** (a small Streamlit chat screen used to test the backend by hand). Full one-time setup, with explanations: [docs/SETUP.md](docs/SETUP.md). Commands below are run from the repository root.

**Once (first time only)**
```
uv sync                                             # install dependencies
cp .env.example .env                                # then edit .env (see below)
uv run python scripts/build_interim.py              # parse and clean the documents
uv run python scripts/build_chunks.py               # split them into chunks
# start PostgreSQL + pgvector (docs/SETUP.md step 8), then:
uv run python scripts/load_vectorstore.py           # embed the chunks and load the database
```
In `.env` set at least `OPENROUTER_API_KEY`, `CHAT_MODEL`, `POSTGRES_PASSWORD` (and `POSTGRES_PORT` if 5432 is taken), and the API keys: `API_KEYS=<key1>:hr,<key2>:employee`. You invent the keys: generate each one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. The role after the colon decides access: `hr` can read salary data, `employee` cannot (see [Access by role](docs/SECURITY.md#access-by-role) for the exact list).

**Every time: backend (terminal 1)**
```
uv run uvicorn hr_assistant.api.app:create_app --factory --port 8000
```
Check it: http://127.0.0.1:8000/health should answer `{"status":"ok","database":true}`. Interactive API documentation: http://127.0.0.1:8000/docs (click **Authorize** and paste a key). Restart it after changing `.env`.

**Every time: frontend test screen (terminal 2)**
```
uv run streamlit run src/hr_assistant/ui/streamlit_app.py
```
Open http://localhost:8501. The screen reads the keys from `.env` itself (you do not paste them), calls the backend, and lets you switch between the `employee` and `hr` role in the sidebar. It shows each answer with its sources and a Details box. It only works while the backend is running. Stop either program with `Ctrl+C` in its terminal.

**No frontend? Ask from the terminal instead:** `uv run python scripts/ask.py "How many days of annual leave do I get?"` (add `--hr` for sensitive documents, `--debug` to see retrieved chunks).

## 7. Repository map

| Path | Purpose |
|---|---|
| `README.md` | This overview. |
| `AGENTS.md` | Rules for AI coding agents working here. |
| [`docs/`](docs/) | All documentation: [ROADMAP](docs/ROADMAP.md), [ARCHITECTURE](docs/ARCHITECTURE.md), [DATA_OVERVIEW](docs/DATA_OVERVIEW.md), [GLOSSARY](docs/GLOSSARY.md), [SETUP](docs/SETUP.md), [DECISIONS](docs/DECISIONS.md), [LEARNING_LOG](docs/LEARNING_LOG.md), [SECURITY](docs/SECURITY.md), [EVALUATION](docs/EVALUATION.md). |
| [`knowledge_base/`](knowledge_base/) | The raw PDF/Excel source documents. **Never modified.** |
| [`data/`](data/) | Generated data: `interim/` (parsed), `processed/` (cleaned + chunks), `samples/` (small committed examples). |
| [`notebooks/`](notebooks/) | Exploration and learning experiments. |
| [`src/hr_assistant/`](src/hr_assistant/) | The application package, one sub-folder per pipeline stage (all stages implemented). `pipeline.py` wires the stages together. |
| [`tests/`](tests/) | `unit/` and `integration/` tests. |
| [`evaluation/`](evaluation/) | Question datasets and evaluation run results. |
| [`scripts/`](scripts/) | Small command-line helpers. |
| [`config/`](config/) | Non-secret configuration. |
| [`deploy/`](deploy/) | Docker, CI and monitoring setup. |

Every empty directory has its own `README.md` explaining what will go there.

## 8. How the project will evolve

The journey is split into 11 phases (full detail in [docs/ROADMAP.md](docs/ROADMAP.md)):

0. Foundations → 1. Data inspection → 2. Parsing & cleaning → 3. Chunking → 4. Embeddings → 5. pgvector storage → 6. Retrieval & generation → 7. Evaluation → 8. FastAPI → 9. Testing, monitoring, security → 10. Production deployment.

Rules of the game:

- **Documentation first**, then small, explained code increments.
- **One phase at a time**; each ends with something you can run and understand.
- **Measure before optimizing**: evaluation (phase 7) guides later improvements.
- Notebooks for discovery, `src/` for code that is kept.

## 9. Working with AI coding agents

Read [AGENTS.md](AGENTS.md). In short: agents must not write application code until asked, and must explain what they do in a beginner-friendly way.

## 10. License

See [LICENSE](LICENSE). The sample HR data originates from a separate open-source project; check its license before redistributing.
