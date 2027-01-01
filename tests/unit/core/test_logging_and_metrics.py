import json
import logging

from hr_assistant.core.logging import JsonFormatter
from hr_assistant.core.metrics import Metrics


def test_json_formatter_outputs_one_json_object_with_extra_fields():
    record = logging.LogRecord("x", logging.INFO, "f.py", 1, "request", None, None)
    record.fields = {"status": 200}

    entry = json.loads(JsonFormatter().format(record))

    assert entry["message"] == "request"
    assert entry["level"] == "INFO"
    assert entry["status"] == 200


def test_metrics_count_by_labels_and_render_prometheus_text():
    metrics = Metrics()
    metrics.inc("requests_total", path="/ask")
    metrics.inc("requests_total", path="/ask")
    metrics.inc("requests_total", path="/health")
    metrics.inc("tokens_total", 2.5)

    assert metrics.get("requests_total", path="/ask") == 2
    text = metrics.render()
    assert 'requests_total{path="/ask"} 2' in text
    assert "tokens_total 2.5" in text
