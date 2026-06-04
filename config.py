from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_api_key: str = Field(default="change-me", alias="APP_API_KEY")
    workspace: Path = Field(default=Path("."), alias="CASE_WORKSPACE")
    data_dir: Path = Field(default=Path("data"), alias="CASE_DATA_DIR")
    outputs_dir: Path = Field(default=Path("outputs"), alias="CASE_OUTPUTS_DIR")

    codex_enabled: bool = Field(default=True, alias="CODEX_ENABLED")
    codex_command: str = Field(default="codex", alias="CODEX_COMMAND")
    codex_model: Optional[str] = Field(default=None, alias="CODEX_MODEL")
    codex_timeout_seconds: int = Field(default=1800, alias="CODEX_TIMEOUT_SECONDS")

    public_base_url: Optional[str] = Field(default=None, alias="PUBLIC_BASE_URL")

    def resolve_workspace(self) -> Path:
        return self.workspace.expanduser().resolve()

    def resolve_outputs_dir(self) -> Path:
        path = self.outputs_dir
        if not path.is_absolute():
            path = self.resolve_workspace() / path
        return path

    def resolve_data_dir(self) -> Path:
        path = self.data_dir
        if not path.is_absolute():
            path = self.resolve_workspace() / path
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
