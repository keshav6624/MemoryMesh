from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, SecretStr, StringConstraints, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]
ModelName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_origin: HttpUrl | None = None
    db_path: Path = Path("data/memorymesh.db")
    llm_provider: Literal["ollama", "groq", "disabled"] = "ollama"
    llm_model: ModelName = Field(
        default_factory=lambda data: (
            "openai/gpt-oss-20b" if data.get("llm_provider") == "groq" else "llama3.2:3b"
        )
    )
    llm_fallback_enabled: bool = False
    llm_fallback_provider: Literal["ollama"] = "ollama"
    llm_fallback_model: ModelName = "llama3.2:3b"
    ollama_base_url: HttpUrl = HttpUrl("http://127.0.0.1:11434")
    groq_api_key: SecretStr = SecretStr("")
    embedding_model: ModelName = "sentence-transformers/all-MiniLM-L6-v2"
    nli_model: ModelName = "cross-encoder/nli-deberta-v3-xsmall"
    neural_enabled: bool = True
    max_workspace_facts: int = Field(default=500, ge=3)
    max_graph_nodes: int = Field(default=200, ge=1, le=200)
    max_workspaces: int = Field(default=100, ge=1)
    session_ttl_days: int = Field(default=7, ge=1, le=365)

    @model_validator(mode="after")
    def validate_origin(self) -> "Settings":
        origin = self.app_origin
        if origin and any(
            (
                origin.path not in (None, "/"),
                origin.query is not None,
                origin.fragment is not None,
                origin.username is not None,
                origin.password is not None,
            )
        ):
            raise ValueError("APP_ORIGIN must be a web origin")
        if self.app_env == "production" and (origin is None or origin.scheme != "https"):
            raise ValueError("Production requires an HTTPS APP_ORIGIN")
        return self

    @property
    def database_file(self) -> Path:
        return (ROOT / self.db_path).resolve()
