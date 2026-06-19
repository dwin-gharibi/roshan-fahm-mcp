from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_BASE_URL = "https://fahm.roshan-ai.ir"
DEFAULT_INSTANCE_NAME = "default"


class InstanceConfig(BaseModel):
    """Connection details for a single self-hosted Fahm deployment.

    Either provide a pre-issued ``token`` (used verbatim as the Bearer token),
    or ``username`` + ``password`` so the client can log in via
    ``POST /auth/glogin/`` and obtain an ``access_token``.
    """

    base_url: str = Field(
        default=DEFAULT_BASE_URL,
        description="Host root of the Fahm deployment, e.g. https://fahm.roshan-ai.ir "
        "(endpoints are under /api/..., login under /auth/glogin/).",
    )
    token: str | None = Field(
        default=None,
        description="Pre-issued Bearer access token. If set, login is skipped.",
    )
    username: str | None = Field(
        default=None,
        description="Username for POST /auth/glogin/ (when no token is set).",
    )
    password: str | None = Field(
        default=None,
        description="Password for POST /auth/glogin/ (when no token is set).",
    )
    verify_ssl: bool = Field(
        default=True,
        description="Whether to verify TLS certificates (disable for self-signed dev hosts).",
    )
    timeout: float = Field(
        default=60.0,
        description="Per-request timeout in seconds.",
    )

    def normalized_base_url(self) -> str:
        """Return ``base_url`` without a trailing slash."""
        return self.base_url.rstrip("/")


class Settings(BaseSettings):
    """Top-level settings, populated from the ``ROSHAN_FAHM__`` env namespace."""

    model_config = SettingsConfigDict(
        env_prefix="ROSHAN_FAHM__",
        env_nested_delimiter="__",
        extra="ignore",
    )

    instances: dict[str, InstanceConfig] = Field(default_factory=dict)
    default_instance: str = DEFAULT_INSTANCE_NAME
    log_level: str = "INFO"

    def resolve(self, instance: str | None) -> InstanceConfig:
        """Return the :class:`InstanceConfig` for ``instance``.

        When ``instance`` is ``None`` the configured ``default_instance`` is
        used. Raises a clear :class:`KeyError` listing the known instances if
        the requested instance is not configured.
        """
        name = instance or self.default_instance
        try:
            return self.instances[name]
        except KeyError:
            known = ", ".join(sorted(self.instances)) or "(none configured)"
            raise KeyError(
                f"Unknown Fahm instance {name!r}. Known instances: {known}. "
                "Configure it via ROSHAN_FAHM__INSTANCES__<NAME>__BASE_URL "
                "(and TOKEN or USERNAME/PASSWORD), or set the shorthand "
                "ROSHAN_FAHM_BASE_URL / ROSHAN_FAHM_USERNAME / ROSHAN_FAHM_PASSWORD."
            ) from None


def _synthesize_shorthand(settings: Settings) -> Settings:
    """Fold the shorthand ``ROSHAN_FAHM_*`` env vars into a ``default`` instance.

    The shorthand variables are a convenience for the common single-instance
    case. They only take effect when an instance with
    :data:`DEFAULT_INSTANCE_NAME` has not already been configured via the nested
    ``ROSHAN_FAHM__INSTANCES__DEFAULT__*`` form.
    """
    base_url = os.environ.get("ROSHAN_FAHM_BASE_URL")
    token = os.environ.get("ROSHAN_FAHM_TOKEN")
    username = os.environ.get("ROSHAN_FAHM_USERNAME")
    password = os.environ.get("ROSHAN_FAHM_PASSWORD")

    if not any([base_url, token, username, password]):
        return settings

    if DEFAULT_INSTANCE_NAME in settings.instances:
        return settings

    settings.instances[DEFAULT_INSTANCE_NAME] = InstanceConfig(
        base_url=base_url or DEFAULT_BASE_URL,
        token=token,
        username=username,
        password=password,
    )
    return settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached :class:`Settings` instance for this process."""
    settings = Settings()
    return _synthesize_shorthand(settings)
