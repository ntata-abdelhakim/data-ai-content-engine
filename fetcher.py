from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urljoin

import requests

HN_TOP_STORIES = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM = "https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
HF_DAILY_PAPERS = "https://huggingface.co/papers"
REDDIT_DATAENGINEERING = "https://www.reddit.com/r/dataengineering/top.json?t=day&limit=25"

KEYWORD_RE = re.compile(
    r"\b(data engineering|data engineer|data pipeline|etl|elt|orchestration|airflow|dagster|dbt|spark|kafka|"
    r"warehouse|lakehouse|streaming|batch|analytics engineering|ai engineering|llm|rag|agent|mlops|"
    r"feature store|vector database|embedding|inference|model serving|gpu|pytorch|transformer)\b",
    re.IGNORECASE,
)


@dataclass
class TrendItem:
    source: str
    title: str
    url: str
    published_at: str | None = None
    score: int | float | None = None
    author: str | None = None
    summary: str = ""

    @property
    def dedupe_key(self) -> str:
        # URL is the primary dedupe key; normalized in storage layer too.
        return self.url.strip().rstrip("/")


class TrendFetcher:
    def __init__(self, *, timeout: int = 20, user_agent: str = "personal-data-ai-content-engine/1.0") -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent,
                "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
            }
        )

    def fetch_all(self, *, limit_per_source: int = 10) -> list[TrendItem]:
        items: list[TrendItem] = []
        sources = [
            ("hackernews", lambda: self.fetch_hacker_news(limit=limit_per_source)),
            ("huggingface_daily_papers", lambda: self.fetch_huggingface_daily_papers(limit=limit_per_source)),
            ("reddit_r_dataengineering", lambda: self.fetch_reddit_dataengineering(limit=limit_per_source)),
        ]
        for name, fn in sources:
            try:
                items.extend(fn())
            except Exception as exc:  # noqa: BLE001 - keep pipeline running when one source fails
                print(f"[warn] Failed to fetch {name}: {exc}")
        # Stable, readable ordering by source then score desc
        return items

    def fetch_hacker_news(self, *, limit: int = 10) -> list[TrendItem]:
        resp = self.session.get(HN_TOP_STORIES, timeout=self.timeout)
        resp.raise_for_status()
        story_ids = resp.json()[:120]
        results: list[TrendItem] = []
        for story_id in story_ids:
            if len(results) >= limit:
                break
            try:
                item_resp = self.session.get(HN_ITEM.format(item_id=story_id), timeout=self.timeout)
                item_resp.raise_for_status()
                item = item_resp.json() or {}
            except requests.RequestException:
                continue
            if item.get("type") != "story" or item.get("dead") or item.get("deleted"):
                continue
            title = (item.get("title") or "").strip()
            url = (item.get("url") or f"https://news.ycombinator.com/item?id={story_id}").strip()
            if not title or not url:
                continue
            text_blob = f"{title} {item.get('text') or ''}"
            if not self._is_relevant(text_blob, source="hackernews"):
                continue
            published = self._ts_to_iso(item.get("time"))
            results.append(
                TrendItem(
                    source="hackernews",
                    title=title,
                    url=url,
                    published_at=published,
                    score=item.get("score"),
                    author=item.get("by"),
                    summary="Hacker News discussion relevant to Data/AI engineering.",
                )
            )
        return results

    def fetch_huggingface_daily_papers(self, *, limit: int = 10) -> list[TrendItem]:
        # Use the public page and parse embedded paper links. This avoids fragile private endpoints.
        resp = self.session.get(HF_DAILY_PAPERS, timeout=self.timeout)
        resp.raise_for_status()
        html = resp.text

        # Match paper pages like /papers/2401.12345 and capture a nearby title if present.
        # The HF page includes paper links multiple times; dedupe by URL.
        seen: set[str] = set()
        results: list[TrendItem] = []

        # Pattern 1: links with visible anchor text (best-effort)
        anchor_re = re.compile(r'<a[^>]+href="(/papers/[^"#?]+)"[^>]*>(.*?)</a>', re.IGNORECASE | re.DOTALL)
        for href, raw_text in anchor_re.findall(html):
            if len(results) >= limit:
                break
            url = urljoin("https://huggingface.co", href)
            if url in seen:
                continue
            title = self._clean_html_text(raw_text)
            if len(title) < 8:
                continue
            # Skip nav/footer noise
            if title.lower() in {"papers", "daily papers"}:
                continue
            seen.add(url)
            results.append(
                TrendItem(
                    source="huggingface_daily_papers",
                    title=title,
                    url=url,
                    published_at=None,
                    score=None,
                    author=None,
                    summary="Recent paper surfaced on Hugging Face Daily Papers (AI/ML relevance).",
                )
            )

        # Pattern 2 fallback: unique /papers/... IDs from page
        if not results:
            for match in re.finditer(r'href="(/papers/(\d{4}\.\d{4,5}(?:v\d+)?))"', html):
                if len(results) >= limit:
                    break
                href = match.group(1)
                paper_id = match.group(2)
                url = urljoin("https://huggingface.co", href)
                if url in seen:
                    continue
                seen.add(url)
                results.append(
                    TrendItem(
                        source="huggingface_daily_papers",
                        title=f"Hugging Face Daily Paper {paper_id}",
                        url=url,
                        summary="Recent paper surfaced on Hugging Face Daily Papers.",
                    )
                )

        return results[:limit]

    def fetch_reddit_dataengineering(self, *, limit: int = 10) -> list[TrendItem]:
        resp = self.session.get(REDDIT_DATAENGINEERING, timeout=self.timeout)
        resp.raise_for_status()
        payload = resp.json()
        children = (((payload or {}).get("data") or {}).get("children") or [])
        results: list[TrendItem] = []
        for child in children:
            if len(results) >= limit:
                break
            data = child.get("data") or {}
            if data.get("stickied") or data.get("over_18"):
                continue
            title = (data.get("title") or "").strip()
            permalink = data.get("permalink") or ""
            url = urljoin("https://www.reddit.com", permalink) if permalink else (data.get("url") or "").strip()
            if not title or not url:
                continue
            if not self._is_relevant(f"{title} {data.get('selftext') or ''}", source="reddit"):
                # r/dataengineering is usually relevant, but keep a light filter.
                pass
            created = data.get("created_utc")
            results.append(
                TrendItem(
                    source="reddit_r_dataengineering",
                    title=title,
                    url=url,
                    published_at=self._ts_to_iso(created),
                    score=data.get("score"),
                    author=data.get("author"),
                    summary="Top r/dataengineering discussion.",
                )
            )
        return results

    @staticmethod
    def _ts_to_iso(ts: Any) -> str | None:
        if ts is None:
            return None
        try:
            return datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat()
        except (TypeError, ValueError, OSError):
            return None

    @staticmethod
    def _clean_html_text(raw: str) -> str:
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def _is_relevant(text: str, *, source: str) -> bool:
        if source == "reddit":
            # Most posts in r/dataengineering are relevant; avoid over-filtering.
            return True
        if source == "huggingface_daily_papers":
            return True
        return bool(KEYWORD_RE.search(text or ""))


def to_dicts(items: list[TrendItem]) -> list[dict[str, Any]]:
    return [asdict(item) for item in items]
