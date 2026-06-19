"""Tests for configuration loading and instance resolution."""

from __future__ import annotations

import pytest

from roshan_fahm_mcp import config
from roshan_fahm_mcp.config import (
    DEFAULT_BASE_URL,
    InstanceConfig,
    Settings,
    _synthesize_shorthand,
)


def test_defaults() -> None:
    settings = Settings()
    assert settings.default_instance == "default"
    assert settings.log_level == "INFO"
    assert settings.instances == {}


def test_instance_config_defaults() -> None:
    cfg = InstanceConfig()
    assert cfg.base_url == DEFAULT_BASE_URL
    assert cfg.token is None
    assert cfg.verify_ssl is True
    assert cfg.timeout == 60.0


def test_default_base_url_is_host_root() -> None:
    assert DEFAULT_BASE_URL == "https://fahm.roshan-ai.ir"
    assert not DEFAULT_BASE_URL.endswith("/api")


def test_normalized_base_url_strips_trailing_slash() -> None:
    cfg = InstanceConfig(base_url="https://x.test/")
    assert cfg.normalized_base_url() == "https://x.test"


def test_resolve_unknown_instance_raises_keyerror(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ROSHAN_FAHM_TOKEN", "t")
    settings = _synthesize_shorthand(Settings())
    with pytest.raises(KeyError) as exc:
        settings.resolve("does-not-exist")
    assert "Unknown Fahm instance" in str(exc.value)
    assert "default" in str(exc.value)


def test_shorthand_login_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_FAHM_BASE_URL", "https://short.fahm/api")
    monkeypatch.setenv("ROSHAN_FAHM_USERNAME", "short-user")
    monkeypatch.setenv("ROSHAN_FAHM_PASSWORD", "short-pass")
    settings = _synthesize_shorthand(Settings())
    default = settings.resolve(None)
    assert default.base_url == "https://short.fahm/api"
    assert default.username == "short-user"
    assert default.password == "short-pass"


def test_shorthand_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_FAHM_TOKEN", "tok-123")
    settings = _synthesize_shorthand(Settings())
    assert settings.resolve(None).token == "tok-123"


def test_nested_env_multiple_instances(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "ROSHAN_FAHM__INSTANCES__TENANTA__BASE_URL", "https://a.fahm/api"
    )
    monkeypatch.setenv("ROSHAN_FAHM__INSTANCES__TENANTA__TOKEN", "tok-a")
    monkeypatch.setenv("ROSHAN_FAHM__INSTANCES__TENANTB__USERNAME", "ub")
    monkeypatch.setenv("ROSHAN_FAHM__INSTANCES__TENANTB__PASSWORD", "pb")
    monkeypatch.setenv("ROSHAN_FAHM__DEFAULT_INSTANCE", "tenanta")
    settings = _synthesize_shorthand(Settings())
    assert settings.default_instance == "tenanta"
    assert settings.resolve("tenanta").base_url == "https://a.fahm/api"
    assert settings.resolve("tenanta").token == "tok-a"
    b = settings.resolve("tenantb")
    assert b.username == "ub"
    assert b.password == "pb"


def test_nested_takes_precedence_over_shorthand(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ROSHAN_FAHM__INSTANCES__DEFAULT__TOKEN", "nested-token")
    monkeypatch.setenv("ROSHAN_FAHM_TOKEN", "short-token")
    settings = _synthesize_shorthand(Settings())
    assert settings.resolve("default").token == "nested-token"


def test_resolve_none_uses_default_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ROSHAN_FAHM__INSTANCES__PRIMARY__TOKEN", "tok")
    monkeypatch.setenv("ROSHAN_FAHM__DEFAULT_INSTANCE", "primary")
    settings = _synthesize_shorthand(Settings())
    assert settings.resolve(None).token == "tok"


def test_get_settings_cached() -> None:
    config.get_settings.cache_clear()
    a = config.get_settings()
    b = config.get_settings()
    assert a is b
