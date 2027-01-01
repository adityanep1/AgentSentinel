import os

import pytest

from core.llm_providers import openai_provider as adapter


@pytest.fixture
def local_env(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    monkeypatch.setattr(adapter, "_ENV_FILE", path)
    for name in ("OPENAI_MODEL", "OPENAI_BASE_URL", "OPENAI_API_KEY", "OPENAI_TIMEOUT_SECONDS"):
        monkeypatch.delenv(name, raising=False)
    path.write_text(
        "OPENAI_MODEL=fixture-model\nOPENAI_BASE_URL=https://example.invalid/v1\n"
        "OPENAI_API_KEY=fixture-${HOME}\nOPENAI_TIMEOUT_SECONDS=3\n",
        encoding="utf-8-sig",
    )
    return path


def test_local_settings_are_private_and_literal(local_env):
    settings = adapter.Settings.from_env()
    assert settings.model == "fixture-model"
    assert settings.api_key == "fixture-${HOME}"
    assert settings.timeout_seconds == 3
    assert "OPENAI_API_KEY" not in os.environ
    assert settings.api_key not in repr(settings)


def test_process_precedence(local_env, monkeypatch):
    monkeypatch.setenv("OPENAI_MODEL", "override")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-override")
    settings = adapter.Settings.from_env()
    assert settings.model == "override"
    assert settings.api_key == "fixture-override"
    assert settings.base_url == "https://example.invalid/v1"


def test_empty_process_key_does_not_fall_back(local_env, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        adapter.Settings.from_env()


def test_missing_file(local_env, monkeypatch):
    monkeypatch.setattr(adapter, "_ENV_FILE", local_env.with_name("missing"))
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        adapter.Settings.from_env()


@pytest.mark.parametrize("model", ["YOUR_SUPPORTED_MODEL_ID", "replace-model"])
def test_placeholder_model(local_env, monkeypatch, model):
    monkeypatch.setenv("OPENAI_MODEL", model)
    with pytest.raises(ValueError, match="OPENAI_MODEL"):
        adapter.Settings.from_env()
