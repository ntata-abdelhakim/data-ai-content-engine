from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import requests

from fetcher import TrendItem


SYSTEM_PROMPT = """You are a content assistant for a Master 1 SIIA student (Information Systems & AI) who is learning modern Data Engineering and AI Engineering in public.

Voice & constraints:
- Practical, curious, honest "learning-in-public" tone (not guru/hype).
- Write as a Master's student building skills for Data/AI engineering roles.
- Never invent personal experience, metrics, credentials, or results.
- Ground claims in the provided source item; if uncertain, say so.
- Make it useful for other learners (clear takeaway, concrete angle).

Output format:
- Return ONLY valid JSON (no markdown fences) with keys:
  - linkedin_post: string
  - article_outline_markdown: string
"""


@dataclass
class GeneratedContent:
    linkedin_post: str
    article_outline_markdown: str
    raw: dict[str, Any]


class ContentGenerator:
    def __init__(self, *, api_key: str, model: str, base_url: str, timeout: int = 30) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
        )

    @property
    def chat_completions_url(self) -> str:
        return f"{self.base_url}/chat/completions"

    def generate(self, item: TrendItem) -> GeneratedContent:
        user_prompt = self._build_user_prompt(item)
        base_payload = {
            "model": self.model,
            "temperature": 0.7,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        }

        # Try with JSON response_format first; some providers/models reject or fail it.
        attempts = [
            {**base_payload, "response_format": {"type": "json_object"}},
            base_payload,
        ]
        last_error: Exception | None = None
        for payload in attempts:
            try:
                resp = self.session.post(self.chat_completions_url, json=payload, timeout=self.timeout)
                if resp.status_code >= 400:
                    # Retry on JSON validation / response_format issues.
                    body = (resp.text or "")[:500]
                    if "json_validate_failed" in body or "response_format" in body.lower():
                        last_error = RuntimeError(f"LLM API error {resp.status_code}: {body}")
                        continue
                    raise RuntimeError(f"LLM API error {resp.status_code}: {body}")
                data = resp.json()
                content = (((data.get("choices") or [{}])[0]).get("message") or {}).get("content")
                if not isinstance(content, str) or not content.strip():
                    raise RuntimeError("LLM API returned an empty message content")

                parsed = self._parse_json_content(content)
                linkedin_post = (parsed.get("linkedin_post") or "").strip()
                article_outline = (parsed.get("article_outline_markdown") or "").strip()
                if not linkedin_post or not article_outline:
                    raise RuntimeError("LLM response missing required keys: linkedin_post/article_outline_markdown")

                # Hard guardrail: ensure source URL appears somewhere for traceability.
                if item.url not in linkedin_post and item.url not in article_outline:
                    article_outline += f"\n\n## Source\n- {item.title}: {item.url}\n"

                return GeneratedContent(
                    linkedin_post=linkedin_post,
                    article_outline_markdown=article_outline,
                    raw=parsed,
                )
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                continue

        raise RuntimeError(f"Failed to generate valid content after retries: {last_error}")

    @staticmethod
    def _build_user_prompt(item: TrendItem) -> str:
        return f"""Create content from this trend.

Source: {item.source}
Title: {item.title}
URL: {item.url}
Published: {item.published_at or 'unknown'}
Score/engagement: {item.score if item.score is not None else 'unknown'}
Author: {item.author or 'unknown'}
Context: {item.summary}

Requirements for linkedin_post:
- 120-220 words
- Strong first line (hook)
- Practical takeaway for aspiring Data/AI engineers
- 1 short CTA question at the end
- 3-5 hashtags max
- Include the source URL naturally near the end

Requirements for article_outline_markdown:
- A structured long-form technical article OUTLINE (not the full article)
- Include: title, target audience, estimated reading time, learning goals, 5-8 section headings with bullet points, practical mini-project idea, pitfalls/common mistakes, and a "what I'll learn next" section
- Keep the Master 1 SIIA student voice (learning in public, practical)
- Mention Data Engineering / AI Engineering relevance clearly
"""

    @staticmethod
    def _parse_json_content(content: str) -> dict[str, Any]:
        text = content.strip()
        # Strip accidental code fences
        if text.startswith("```"):
            text = re.sub(r"^```[a-zA-Z0-9_-]*\n?", "", text)
            text = re.sub(r"\n?```$", "", text).strip()
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            # Last-resort: extract first JSON object
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if not match:
                raise
            obj = json.loads(match.group(0))
        if not isinstance(obj, dict):
            raise RuntimeError("LLM JSON response must be an object")
        return obj
