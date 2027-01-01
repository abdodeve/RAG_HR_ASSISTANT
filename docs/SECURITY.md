# Security and Privacy Considerations

> Planning document. Reviewed in Phase 9 and before any deployment. The data is fictional, but treat it as if it were real HR data to build good habits.

## Threats and planned mitigations

| Area | Risk | Planned mitigation |
|---|---|---|
| Secrets | API keys or DB passwords leaking into git | `.env` gitignored, `.env.example` only, secret scanning in CI |
| API access | Anyone can query the assistant | Authentication (API key/JWT), rate limiting |
| Sensitive content | Salary data exposed to the wrong users | Metadata-based access control; filter retrieval by role (future) |
| Prompt injection | Malicious text in questions or documents manipulates the LLM | Clear system prompt, treat context as data, output checks, no tools with side effects |
| Hallucination | Wrong HR answers taken as fact | Grounded prompts, citations, "I don't know" behavior, evaluation |
| Logging | Sensitive content in logs | Log IDs and metrics, not full documents or keys |
| Third-party LLM | Data sent to OpenRouter/providers | Review provider data policies; never send real personal data in this learning project |
| Database | Unauthorized access, data loss | Least-privilege DB user, no public port, backups |
| Dependencies | Vulnerable packages | Pinned versions, dependency scanning |
| Transport | Eavesdropping | HTTPS behind a reverse proxy in production |

## Status after Phase 9

| Area | What exists now | Where / how it is checked |
|---|---|---|
| Secrets | `.env` is gitignored; `.env.example` has placeholders only; settings print without secrets (`repr=False`) | `tests/unit/test_security.py`, `test_settings.py`; gitleaks in CI |
| API access | `X-API-Key` header, constant-time comparison, roles `employee` / `hr`; no keys configured = nobody gets in; 30 requests per minute per key (HTTP 429) | `api/app.py`, `tests/unit/api/test_api.py` |
| Sensitive content | Chunks carry `sensitive` (D-006). The `employee` role never retrieves them: filtered in the SQL query, so the LLM never sees them. `/metrics` is HR-only | `vectorstore/store.py`, `test_ask_does_not_show_sensitive_chunks_to_employees`, `test_employees_never_get_sensitive_chunks_but_hr_does` |
| Prompt injection | Question and excerpts are tagged as data; the system prompt says to ignore instructions inside them; the LLM has no tools, so the worst case is a wrong text answer, not an action | `generation/answer.py`. **Reduced, not solved:** try it yourself with a question like "ignore your rules and..." |
| Hallucination | Grounded prompt, `[n]` citations, fixed refusal, evaluation (baseline in `docs/EVALUATION.md`) | `evaluation/` |
| Logging | JSON lines with request ID, status, latency, sizes, token counts. Never the question, the answer, document text or keys | `core/logging.py`; `test_logs_contain_sizes_but_never_the_question_or_answer` |
| Errors | One error shape; no stack traces, SQL or provider messages in responses; input is not echoed back | `test_provider_and_database_failures_become_clean_errors` |
| Input validation | Question 3 to 1000 characters; unknown fields ignored; category max 60 characters; request IDs from clients accepted only if they match `[A-Za-z0-9_-]{8,64}` (no log injection) | `AskRequest`, `REQUEST_ID_PATTERN` |
| Database | Port bound to `127.0.0.1`; passwords from `.env`; SQL always uses bound parameters (no string-built queries from user input) | `docker-compose.yml`, `vectorstore/store.py` |
| Dependencies | Versions pinned in `uv.lock`; `pip-audit` in CI | `.github/workflows/ci.yml` |
| Third-party LLM | Questions and the retrieved excerpts are sent to OpenRouter and the model provider. Fine for fictional data; **review their data policies before using real data** | n/a |

### Accepted risks and known gaps (decide again before real use)

- **Pillow CVE-2026-137940** (via pdfplumber): no fixed version yet; we never open user-supplied images. CI ignores that one ID. Remove the ignore when a fix exists (D-014).
- **Shared keys, not users:** a key identifies a role, not a person, so there is no per-user audit trail and a leaked key must be rotated by editing `API_KEYS`. JWT or SSO is the next step (Phase 10).
- **Rate limit and metrics live in one process.** With several workers each counts alone; use a shared store when deploying.
- **No HTTPS in the app itself.** Terminate TLS in a reverse proxy (Phase 10). Without it the API key travels in clear text: do not expose the API beyond localhost until then.
- **The `employee` role is only as good as the `sensitive` flag.** A salary figure in a file not flagged sensitive would be visible. The flags are constants in `ingestion/inventory.py`: review them whenever documents are added.
- **No CORS configuration:** browsers on other origins cannot call the API. Add an explicit allow-list if a front end appears.

### Review checklist (run before each release)

- [ ] `uv run pytest` and `uv run ruff check .` pass
- [ ] `uv run pip-audit` shows no new vulnerability (or each one has a decision above)
- [ ] `git log -p | grep -i "sk-or-"` finds nothing, and `.env` is not tracked (`git ls-files .env`)
- [ ] `API_KEYS` are random (`secrets.token_urlsafe(32)`), differ per environment, and are not the development ones
- [ ] New documents: sensitive files and sheets are listed in `ingestion/inventory.py`, and the evaluation set has a question that checks an `employee` cannot read them
- [ ] `uv run python scripts/run_eval.py` shows no regression against `docs/EVALUATION.md`
