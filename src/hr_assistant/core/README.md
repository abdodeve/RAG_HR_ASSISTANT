# src/hr_assistant/core

Shared building blocks used by every stage.

| File | Purpose |
|---|---|
| `settings.py` | `Settings` dataclass and `load_settings()`: the only place that reads `.env` and the environment. API keys are parsed into `{key: role}`. |
| `logging.py` | JSON-lines logging (`setup_logging`). Rule: IDs, sizes, timings, never content or secrets. |
| `metrics.py` | Tiny in-memory counters that print the Prometheus text format (`/metrics`). |

> Status: implemented (phases 4, 8, 9).
