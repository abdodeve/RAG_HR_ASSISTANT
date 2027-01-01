"""Security guards: things that must stay true so a mistake is caught before it is pushed."""

import re
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SECRET_PATTERNS = [
    re.compile(r"sk-or-v1-[A-Za-z0-9]{20,}"),  # OpenRouter key
    re.compile(r"sk-[A-Za-z0-9]{32,}"),  # OpenAI-style key
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def tracked_text_files() -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git not available")
    suffixes = {".py", ".md", ".toml", ".yml", ".yaml", ".json", ".example", ".txt", ".cfg"}
    return [REPO_ROOT / p for p in out.splitlines() if Path(p).suffix in suffixes]


def test_no_secret_looks_committed():
    for path in tracked_text_files():
        if path.name == "uv.lock" or not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in SECRET_PATTERNS:
            assert not pattern.search(text), f"possible secret in {path.relative_to(REPO_ROOT)}"


def test_env_example_has_placeholders_only():
    text = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")

    assert "OPENROUTER_API_KEY=your-key-here" in text
    assert "POSTGRES_PASSWORD=change-me" in text
    assert re.search(r"^API_KEYS=\s*$", text, re.MULTILINE)  # no real keys in the template


def test_env_example_lists_every_setting_the_code_reads():
    settings_source = (REPO_ROOT / "src/hr_assistant/core/settings.py").read_text(encoding="utf-8")
    names = set(re.findall(r'env\.get\("([A-Z_]+)"', settings_source))
    example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")

    missing = {n for n in names if f"{n}=" not in example}
    assert not missing, f"add to .env.example: {missing}"


def test_database_port_is_bound_to_localhost_in_compose():
    compose = (REPO_ROOT / "deploy/docker/docker-compose.yml").read_text(encoding="utf-8")

    assert '"127.0.0.1:' in compose
