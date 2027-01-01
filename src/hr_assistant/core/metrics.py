"""A tiny in-memory metrics registry that prints the Prometheus text format.

Why not the `prometheus_client` library? For a learning project, ~40 lines you can read beat
a dependency. The format is the same, so Prometheus/Grafana can scrape `/metrics` later.
Counters only go up; "sums" are used for latency (average = sum / count).
"""

import threading
from collections import defaultdict


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._values: dict[tuple[str, tuple], float] = defaultdict(float)

    def inc(self, name: str, amount: float = 1.0, **labels: str) -> None:
        with self._lock:
            self._values[(name, tuple(sorted(labels.items())))] += amount

    def get(self, name: str, **labels: str) -> float:
        return self._values.get((name, tuple(sorted(labels.items()))), 0.0)

    def render(self) -> str:
        """Prometheus text exposition format, one line per series, sorted for stable output."""
        with self._lock:
            items = sorted(self._values.items())
        lines = []
        for (name, labels), value in items:
            label_text = ",".join(f'{k}="{v}"' for k, v in labels)
            suffix = f"{{{label_text}}}" if label_text else ""
            lines.append(f"{name}{suffix} {value:g}")
        return "\n".join(lines) + "\n"
