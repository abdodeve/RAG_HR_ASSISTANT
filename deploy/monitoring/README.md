# deploy/monitoring

What is observable today, with no extra service:

- **Logs:** one JSON line per request on stdout (`request_id`, `path`, `status`, `latency_ms`, `role`; for `/ask` also `question_chars`, `chunks_retrieved`, `top_score`, `refused`, `tokens`, `pipeline_ms`). Never question or answer text.
- **Metrics:** `GET /metrics` (HR key), Prometheus text format: `http_requests_total`, `http_request_seconds_sum`, `ask_total{outcome}`, `llm_tokens_total{kind}`, `auth_failures_total`, `rate_limited_total`.
- **Health:** `GET /health` returns 503 when the database is unreachable.

Average latency = `http_request_seconds_sum / http_requests_total` per path. A Prometheus scrape config and Grafana dashboard are for Phase 10.

> Status: instrumentation done (phase 9); dashboards not built.
