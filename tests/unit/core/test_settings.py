import pytest

from hr_assistant.core.settings import Settings, parse_api_keys


def test_parse_api_keys_reads_key_role_pairs():
    assert parse_api_keys("abc:hr, def:employee") == {"abc": "hr", "def": "employee"}


def test_parse_api_keys_defaults_to_employee_and_allows_empty():
    assert parse_api_keys("abc") == {"abc": "employee"}
    assert parse_api_keys("") == {}


def test_parse_api_keys_rejects_unknown_role():
    with pytest.raises(ValueError):
        parse_api_keys("abc:admin")


def test_database_url_is_built_from_parts():
    settings = Settings(
        postgres_user="u", postgres_password="p", postgres_host="h", postgres_port=1
    )
    assert settings.database_url == "postgresql://u:p@h:1/hr_assistant"


def test_secrets_are_not_printed():
    settings = Settings(
        openrouter_api_key="sk-secret", postgres_password="pw", api_keys={"k": "hr"}
    )
    assert "sk-secret" not in repr(settings)
    assert "pw" not in repr(settings).replace("postgres_password", "")
    assert "'k'" not in repr(settings)


def test_api_url_has_a_local_default():
    assert Settings().api_url == "http://127.0.0.1:8000"
