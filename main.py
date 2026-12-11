from __future__ import annotations

import argparse
import sys
from dataclasses import asdict

from config import load_settings
from fetcher import TrendFetcher
from generator import ContentGenerator
from storage import HistoryStore, save_markdown_draft, utc_now
from typefully_client import TypefullyClient


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Daily Data/AI Engineering content engine (draft-only).")
    parser.add_argument("--dry-run", action="store_true", help="Fetch + generate + save locally, but do not call Typefully.")
    parser.add_argument("--max-per-source", type=int, default=None, help="Override max items fetched per source.")
    parser.add_argument("--skip-llm", action="store_true", help="For debugging: skip LLM and create placeholder content.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = load_settings()
    max_per_source = args.max_per_source if args.max_per_source is not None else settings.max_items_per_source

    print("[1/5] Loading history...")
    history = HistoryStore(settings.history_file)
    history.load()
    print(f"      Covered URLs: {len(history.data.get('covered_urls', []))}")

    print("[2/5] Fetching trend candidates...")
    fetcher = TrendFetcher(timeout=settings.request_timeout, user_agent=settings.user_agent)
    items = fetcher.fetch_all(limit_per_source=max_per_source)
    print(f"      Fetched {len(items)} candidates")
    fresh_items = history.filter_new_items(items)
    print(f"      New (not covered) candidates: {len(fresh_items)}")
    if not fresh_items:
        print("No new topics found. Nothing to do.")
        return 0

    selected = fresh_items[0]
    print(f"[3/5] Selected topic: [{selected.source}] {selected.title}")
    print(f"      URL: {selected.url}")

    print("[4/5] Generating LinkedIn post + article outline...")
    if args.skip_llm:
        linkedin_post = (
            f"Learning note ({selected.source}): {selected.title}\n\n"
            f"Why it matters for Data/AI engineering: this topic is worth tracking as I build my fundamentals.\n\n"
            f"Source: {selected.url}\n\n"
            "What would you focus on first if you were learning this today?\n"
            "#DataEngineering #AIEngineering #LearningInPublic"
        )
        article_outline = (
            f"# {selected.title}\n\n"
            "## Source\n"
            f"- {selected.url}\n\n"
            "## Outline\n- Placeholder outline (LLM skipped).\n"
        )
    else:
        if not settings.openai_api_key:
            print("ERROR: OPENAI_API_KEY is missing. Set it in .env or environment.", file=sys.stderr)
            return 2
        generator = ContentGenerator(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            base_url=settings.openai_base_url,
            timeout=settings.request_timeout,
        )
        generated = generator.generate(selected)
        linkedin_post = generated.linkedin_post
        article_outline = generated.article_outline_markdown

    typefully_status = "skipped_dry_run" if args.dry_run else "not_sent"
    typefully_response: dict | None = None

    if not args.dry_run:
        print("[5/5] Creating Typefully DRAFT (never publish)...")
        if not settings.typefully_api_key:
            print("ERROR: TYPEFULLY_API_KEY is missing. Set it in .env or environment.", file=sys.stderr)
            return 2
        client = TypefullyClient(api_key=settings.typefully_api_key, timeout=settings.request_timeout)
        social_set_id = client.resolve_social_set_id(settings.typefully_social_set_id)
        try:
            typefully_response = client.create_draft(
                social_set_id=social_set_id,
                text=linkedin_post,
                title=f"[Draft] {selected.title[:80]}",
                # tags omitted by default because Typefully requires existing tag names per social set
            )
            typefully_status = "draft_created"
            print(f"      Typefully draft created (social_set_id={social_set_id}).")
        except Exception as exc:  # noqa: BLE001 - surface integration error but still save locally
            typefully_status = f"error:{exc.__class__.__name__}"
            typefully_response = {"error": str(exc)}
            print(f"      Typefully draft creation failed: {exc}", file=sys.stderr)
    else:
        print("[5/5] Dry run: skipping Typefully API call.")

    draft_path = save_markdown_draft(
        drafts_dir=settings.drafts_dir,
        item=selected,
        linkedin_post=linkedin_post,
        article_outline=article_outline,
        typefully_status=typefully_status,
        typefully_response=typefully_response,
        generated_at=utc_now(),
    )
    history.record(
        item=selected,
        linkedin_post=linkedin_post,
        article_markdown=article_outline,
        draft_path=draft_path,
        typefully_status=typefully_status,
        typefully_response=typefully_response,
    )
    history.save()

    print("\nDone.")
    print(f"- Topic: {selected.title}")
    print(f"- Source: {selected.url}")
    print(f"- Draft file: {draft_path}")
    print(f"- Typefully: {typefully_status}")
    return 0 if not typefully_status.startswith("error:") else 1


if __name__ == "__main__":
    raise SystemExit(main())
