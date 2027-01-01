"""Structured (JSON) logging, one line per event.

JSON lines are easy to search and to feed into a log tool later. The rule for what goes in:
IDs, sizes, timings, counts. Never the full question, the full answer, document text or keys
(see docs/SECURITY.md). Extra fields are passed with `extra={"fields": {...}}`.
"""

import json
import logging
import sys
from datetime import UTC, datetime


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def setup_logging(level: int = logging.INFO) -> None:
    """Send all logs of the `hr_assistant` logger to stdout as JSON. Safe to call twice."""
    logger = logging.getLogger("hr_assistant")
    if any(isinstance(h.formatter, JsonFormatter) for h in logger.handlers):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
