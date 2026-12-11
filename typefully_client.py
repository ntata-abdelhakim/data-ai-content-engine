from __future__ import annotations

from typing import Any

import requests


class TypefullyClient:
    """Minimal Typefully API client (draft-only usage).

    This project intentionally uses Typefully only to create drafts.
    It never calls publish/schedule-now endpoints.
    """

    def __init__(self, *, api_key: str, base_url: str = "https://api.typefully.com", timeout: int = 20) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    def get_current_user(self) -> dict[str, Any]:
        return self._request("GET", "/v2/me")

    def list_social_sets(self, *, limit: int = 10) -> dict[str, Any]:
        return self._request("GET", f"/v2/social-sets?limit={limit}")

    def resolve_social_set_id(self, social_set_id: str | None = None) -> str:
        if social_set_id:
            return str(social_set_id)
        data = self.list_social_sets(limit=10)
        results = data.get("results") or data.get("items") or []
        if not results:
            raise RuntimeError("No Typefully social sets found for this account/API key.")
        first = results[0]
        # API shapes can vary; try common keys.
        for key in ("id", "social_set_id"):
            if key in first and first[key] is not None:
                return str(first[key])
        raise RuntimeError(f"Could not determine social_set_id from Typefully response: {first}")

    def create_draft(
        self,
        *,
        social_set_id: str,
        text: str,
        title: str | None = None,
        tags: list[str] | None = None,
        platforms: list[str] | None = None,
    ) -> dict[str, Any]:
        """Create a Typefully draft (no publish).

        Uses Typefully API v2:
        POST /v2/social-sets/{social_set_id}/drafts

        Payload follows the v2 schema (platforms required). We default to a
        single LinkedIn post draft. This function NEVER publishes/schedules.
        """
        platforms = platforms or ["linkedin"]
        platform_payload: dict[str, Any] = {}
        for platform in platforms:
            # Minimal cross-platform shape: enabled + one post containing text.
            # LinkedIn/X/Threads/etc. accept posts[].text for simple text drafts.
            platform_payload[platform] = {
                "enabled": True,
                "posts": [{"text": text}],
            }

        payload: dict[str, Any] = {
            "platforms": platform_payload,
            # Explicitly keep as draft (no publish/schedule).
            "publish_at": None,
        }
        if title:
            payload["draft_title"] = title
        if tags:
            payload["tags"] = tags

        return self._request("POST", f"/v2/social-sets/{social_set_id}/drafts", json=payload)

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        resp = self.session.request(method, url, timeout=self.timeout, **kwargs)
        content_type = resp.headers.get("content-type", "")
        if resp.status_code >= 400:
            detail = resp.text[:1000]
            raise RuntimeError(f"Typefully API error {resp.status_code} {method} {path}: {detail}")
        if "application/json" in content_type.lower():
            data = resp.json()
            return data if isinstance(data, dict) else {"data": data}
        return {"raw": resp.text, "status_code": resp.status_code}
