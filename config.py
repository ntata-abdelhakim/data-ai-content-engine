from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer (got: {raw!r})") from exc


@dataclass(frozen=True)
class Settings:
    # LLM
    openai_api_key: str
    openai_model: str
    openai_base_url: str

    # Typefully
    typefully_api_key: str
    typefully_social_set_id: str | None

    # App
    max_items_per_source: int
    drafts_dir: Path
    history_file: Path
    request_timeout: int
    user_agent: str

    @property
    def openai_chat_completions_url(self) -> str:
        return f"{self.openai_base_url.rstrip('/')}/chat/completions"


def load_settings() -> Settings:
    drafts_dir = Path(os.getenv("DRAFTS_DIR", "drafts"))
    history_file = Path(os.getenv("HISTORY_FILE", "history.json"))
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip(),
        typefully_api_key=os.getenv("TYPEFULLY_API_KEY", "").strip(),
        typefully_social_set_id=(os.getenv("TYPEFULLY_SOCIAL_SET_ID") or "").strip() or None,
        max_items_per_source=_get_int("MAX_ITEMS_PER_SOURCE", 10),
        drafts_dir=drafts_dir,
        history_file=history_file,
        request_timeout=_get_int("REQUEST_TIMEOUT", 20),
        user_agent=os.getenv("USER_AGENT", "personal-data-ai-content-engine/1.0").strip(),
    )
