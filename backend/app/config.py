from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
JOBS_DIR = DATA_DIR / "jobs"
SETTINGS_PATH = DATA_DIR / "settings.json"
STATIC_DIR = Path(os.environ.get("STATIC_DIR", Path(__file__).resolve().parents[2] / "frontend" / "dist"))

DATA_DIR.mkdir(parents=True, exist_ok=True)
JOBS_DIR.mkdir(parents=True, exist_ok=True)


Provider = Literal["openai", "anthropic"]


class AppSettings(BaseModel):
    provider: Provider = "openai"
    api_key: str = ""
    model: str = "gpt-4o-mini"
    openai_model: str = "gpt-4o-mini"
    anthropic_model: str = "claude-3-5-haiku-latest"


def _defaults_from_env() -> AppSettings:
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if anthropic_key and not openai_key:
        return AppSettings(
            provider="anthropic",
            api_key=anthropic_key,
            model=os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
            anthropic_model=os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
        )
    return AppSettings(
        provider="openai",
        api_key=openai_key,
        model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        openai_model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        anthropic_model=os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
    )


def load_settings() -> AppSettings:
    base = _defaults_from_env()
    if SETTINGS_PATH.exists():
        try:
            stored = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            merged = base.model_dump()
            merged.update({k: v for k, v in stored.items() if v not in (None, "")})
            # Keep env key if stored key empty
            if not merged.get("api_key"):
                merged["api_key"] = base.api_key
            return AppSettings(**merged)
        except Exception:
            return base
    return base


def save_settings(settings: AppSettings) -> AppSettings:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = settings.model_dump()
    SETTINGS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return settings


class SettingsPublic(BaseModel):
    provider: Provider
    model: str
    openai_model: str
    anthropic_model: str
    api_key_set: bool
    api_key_masked: str = ""


def public_settings(settings: AppSettings) -> SettingsPublic:
    key = settings.api_key or ""
    masked = ""
    if key:
        masked = key[:4] + "…" + key[-4:] if len(key) > 8 else "••••"
    return SettingsPublic(
        provider=settings.provider,
        model=settings.model,
        openai_model=settings.openai_model,
        anthropic_model=settings.anthropic_model,
        api_key_set=bool(key),
        api_key_masked=masked,
    )


class SettingsUpdate(BaseModel):
    provider: Provider | None = None
    api_key: str | None = None
    model: str | None = None
    openai_model: str | None = None
    anthropic_model: str | None = None
