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
