# AGENTS.md: Instructions for AI coding agents

Read this file fully before doing anything in this repository.

## 1. Project goals

This is a **learning project**. The owner is a beginner learning Retrieval-Augmented Generation (RAG) by building a complete HR question-answering assistant over fictional HR documents (PDFs and Excel files in `knowledge_base/`), from data exploration to a production-ready deployment.

Two things matter equally:

1. A working, well-engineered application (eventually).
2. **The owner understanding every step.** Learning value beats speed and cleverness.

## 2. Planned technology stack

- Python 3.11+
- LangChain (orchestration: loaders, splitters, retrievers, prompts)
- FastAPI (API)
- PostgreSQL + pgvector (vector store)
- OpenRouter API (LLM and embeddings; OpenAI-compatible endpoint)
- pytest, Ruff, Docker / docker-compose, CI

Do not add other major frameworks or services (other vector DBs, other orchestration frameworks, front-end frameworks) without asking. Record agreed technology choices in `docs/DECISIONS.md`.

## 3. Current stage: documentation first

**The project is in the documentation-and-architecture stage.**

- **Do NOT implement application code, data processing, database code, or API code until the owner explicitly asks for it.** That includes "helpful" scaffolding such as stub functions, `__init__.py` files with content, or dependency files.
- Allowed now: editing Markdown docs, improving the roadmap, adding docs or README placeholders, answering questions, explaining concepts.
- When the owner asks to start a phase, do **only that phase** (see `docs/ROADMAP.md`). Do not run ahead to later phases.
- If a request is ambiguous about whether to write code, ask first.

## 4. Folder conventions

| Path | Rule |
|---|---|
| `knowledge_base/` | Raw source documents. **Read-only. Never edit, rename, move or delete.** |
| `data/interim/`, `data/processed/` | Generated output only. Reproducible from `knowledge_base/` by code. Not committed. |
| `data/samples/` | Tiny committed examples for tests and docs. |
| `notebooks/` | Exploration. Number them (`01_inspect_pdfs.ipynb`). Keep outputs small. |
| `src/hr_assistant/<stage>/` | Kept application code, one sub-package per pipeline stage. No stage imports from a later stage. |
| `tests/unit/`, `tests/integration/` | Mirror the `src/` layout. Unit tests need no network or database. |
| `evaluation/` | Question datasets and results. |
| `config/` | Non-secret settings. |
| `docs/` | All documentation. Update docs when behavior changes. |
| `deploy/` | Docker, CI, monitoring. |

Every directory has a `README.md` stating its purpose. When you add a directory, add one. When a directory gets real content, update its README.

Naming: `snake_case` for Python files/functions, `PascalCase` for classes, Markdown docs in `docs/` use `UPPER_SNAKE.md`.

## 5. Working style: beginner-friendly

- **Explain before and after.** Say what you are about to do and why, then summarize what changed and how to run or verify it.
- **Define terms** on first use (embedding, chunk, top-k...). Add new terms to `docs/GLOSSARY.md`.
- **Small steps.** Prefer many small, understandable changes over one large one.
- **Simple over clever.** Plain readable Python, descriptive names, short functions, comments that explain *why*. No heavy abstractions or metaprogramming.
- **Show alternatives briefly** when a design choice matters, and say why you picked one. Log significant choices in `docs/DECISIONS.md`.
- **Encourage experimentation.** Suggest small exercises or things to inspect (e.g. "print the first 3 chunks and look at them").
- Record what the owner should have learned in `docs/LEARNING_LOG.md` when finishing a phase, if asked.

## 6. Engineering rules (once code exists)

- Never commit secrets. API keys live in `.env` (gitignored); keep `.env.example` current.
- Pin dependencies and document how to install them.
- Add tests with each feature; run them and report real results. Do not claim something works without running it.
- Make pipelines **reproducible and idempotent** (re-running does not duplicate data).
- Treat HR data as sensitive by habit, even though it is fictional: no real personal data, no logging of full document contents or secrets.
- Answers must be grounded in retrieved documents and carry citations; the assistant should say "I don't know" rather than invent.
- Do not commit or push unless the owner asks.

## 7. Documentation map

- `README.md`: overview
- `docs/ROADMAP.md`: phases (the source of truth for what to build next)
- `docs/ARCHITECTURE.md`: components and data flow
- `docs/DATA_OVERVIEW.md`: description of the source files
- `docs/DECISIONS.md`: technology/design decision log
- `docs/GLOSSARY.md`: terms
- `docs/SETUP.md`: environment setup
- `docs/SECURITY.md`: security and privacy considerations
- `docs/LEARNING_LOG.md`: what has been learned per phase
