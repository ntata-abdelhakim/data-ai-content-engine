from __future__ import annotations

import json
import re
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fetcher import TrendItem


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def slugify(text: str, *, max_len: int = 60) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = re.sub(r"-{2,}", "-", text).strip("-")
    return (text[:max_len].rstrip("-") or "post")


def normalize_url(url: str) -> str:
    url = (url or "").strip()
    # Remove common tracking params while keeping the URL readable.
    url = re.sub(r"[?#](utm_[^=&]+=[^&]*&?)+", "", url)
    return url.rstrip("/")


class HistoryStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.data: dict[str, Any] = {"version": 1, "covered_urls": [], "entries": []}
        self._url_set: set[str] = set()

    def load(self) -> None:
        if not self.path.exists():
            self._url_set = set()
            return
        raw = json.loads(self.path.read_text(encoding="utf-8-sig"))
        if isinstance(raw, dict):
            self.data = {
                "version": raw.get("version", 1),
                "covered_urls": list(raw.get("covered_urls", [])),
                "entries": list(raw.get("entries", [])),
            }
        else:
            # Backward-safe fallback
            self.data = {"version": 1, "covered_urls": [], "entries": []}
        self._url_set = {normalize_url(u) for u in self.data.get("covered_urls", []) if isinstance(u, str)}

    def is_covered(self, url: str) -> bool:
        return normalize_url(url) in self._url_set

    def filter_new_items(self, items: list[TrendItem]) -> list[TrendItem]:
        fresh: list[TrendItem] = []
        seen_in_batch: set[str] = set()
        for item in items:
            key = normalize_url(item.url)
            if not key or key in self._url_set or key in seen_in_batch:
                continue
            seen_in_batch.add(key)
            fresh.append(item)
        return fresh

    def record(
        self,
        *,
        item: TrendItem,
        linkedin_post: str,
        article_markdown: str,
        draft_path: Path,
        typefully_status: str,
        typefully_response: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        normalized = normalize_url(item.url)
        now = utc_now().isoformat()
        entry = {
            "timestamp_utc": now,
            "source": item.source,
            "title": item.title,
            "url": item.url,
            "url_normalized": normalized,
            "published_at": item.published_at,
            "score": item.score,
            "author": item.author,
            "draft_path": str(draft_path).replace("\\", "/"),
            "linkedin_post_preview": linkedin_post[:180],
            "article_title": self._extract_article_title(article_markdown),
            "typefully_status": typefully_status,
            "typefully_response": typefully_response or {},
        }
        if normalized and normalized not in self._url_set:
            self.data.setdefault("covered_urls", []).append(normalized)
            self._url_set.add(normalized)
        self.data.setdefault("entries", []).append(entry)
        return entry

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    @staticmethod
    def _extract_article_title(article_markdown: str) -> str | None:
        for line in article_markdown.splitlines():
            line = line.strip()
            if line.startswith("# "):
                return line[2:].strip()
        return None


def build_draft_markdown(
    *,
    item: TrendItem,
    linkedin_post: str,
    article_outline: str,
    generated_at: datetime,
    typefully_status: str,
    typefully_response: dict[str, Any] | None = None,
) -> str:
    meta = {
        "generated_at_local": generated_at.astimezone().isoformat(),
        "generated_at_utc": generated_at.astimezone(timezone.utc).isoformat(),
        "source": item.source,
        "title": item.title,
        "url": item.url,
        "published_at": item.published_at,
        "score": item.score,
        "author": item.author,
        "typefully_status": typefully_status,
    }
    fm_lines = ["---"]
    for k, v in meta.items():
        fm_lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    fm_lines.append("---")

    body = f"""# Daily Draft

## Selected Trend
- **Source:** {item.source}
- **Title:** {item.title}
- **URL:** {item.url}
- **Published:** {item.published_at or 'N/A'}
- **Score:** {item.score if item.score is not None else 'N/A'}

## LinkedIn Post (Draft)

{linkedin_post.strip()}

## Technical Article Outline

{article_outline.strip()}

## Typefully
- Status: {typefully_status}
- Response: `{json.dumps(typefully_response or {}, ensure_ascii=False)}`
"""
    return "\n".join(fm_lines) + "\n\n" + body


def save_markdown_draft(
    *,
    drafts_dir: Path,
    item: TrendItem,
    linkedin_post: str,
    article_outline: str,
    typefully_status: str,
    typefully_response: dict[str, Any] | None = None,
    generated_at: datetime | None = None,
) -> Path:
    generated_at = generated_at or utc_now()
    drafts_dir.mkdir(parents=True, exist_ok=True)
    date_part = generated_at.astimezone().strftime("%Y-%m-%d")
    slug = slugify(item.title)
    path = drafts_dir / f"{date_part}_{slug}.md"
    # Avoid collisions if multiple drafts same day share a slug-ish title.
    counter = 2
    while path.exists():
        path = drafts_dir / f"{date_part}_{slug}-{counter}.md"
        counter += 1
    content = build_draft_markdown(
        item=item,
        linkedin_post=linkedin_post,
        article_outline=article_outline,
        generated_at=generated_at,
        typefully_status=typefully_status,
        typefully_response=typefully_response,
    )
    path.write_text(content, encoding="utf-8")
    return path
