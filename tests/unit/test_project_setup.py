"""Phase 0 sanity tests: the environment and config files are what the docs promise.

These need no network and no API key.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_python_version_is_supported():
    assert sys.version_info >= (3, 11)


def test_env_example_lists_required_variables():
    # .env.example is the template new developers copy, so it must stay current.
    text = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    for name in ("OPENROUTER_API_KEY", "OPENROUTER_BASE_URL", "EMBEDDING_MODEL", "CHAT_MODEL"):
        assert name in text


def test_env_file_is_gitignored():
    # Guards against accidentally committing secrets.
    lines = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in lines
