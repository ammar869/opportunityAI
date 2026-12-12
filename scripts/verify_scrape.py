"""One-off verification: perform a real Olostep scrape of a URL.

Usage (from the project root, after setting OLOSTEP_API_KEY in ``.env``)::

    uv run python scripts/verify_scrape.py https://example.com
    uv run python scripts/verify_scrape.py https://example.com --format markdown --format html

Exit codes: 0 = scrape succeeded, 2 = API key not configured, 1 = other failure.
The API key is never printed.
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import ConfigurationError, get_settings
from app.schemas.olostep import ScrapeRequest
from app.services.olostep_service import OlostepError, OlostepService


async def run(url: str, formats: list[str], preview_chars: int) -> int:
    settings = get_settings()
    async with OlostepService(settings) as service:
        result = await service.create_scrape(
            ScrapeRequest(url_to_scrape=url, formats=formats)  # type: ignore[arg-type]
        )

    content = result.result
    print(f"Scrape ID:          {result.id}")
    print(f"URL scraped:        {result.url_to_scrape}")
    if content.page_metadata:
        print(
            "Page status/title:  "
            f"{content.page_metadata.status_code} / {content.page_metadata.title!r}"
        )
    print(f"Credits consumed:   {result.credits_consumed}")
    print(f"Markdown length:    {len(content.markdown_content or '')}")
    print(f"HTML length:        {len(content.html_content or '')}")
    print(f"Text length:        {len(content.text_content or '')}")
    for name, hosted_url in (
        ("HTML hosted URL", content.html_hosted_url),
        ("Markdown hosted URL", content.markdown_hosted_url),
        ("Text hosted URL", content.text_hosted_url),
    ):
        if hosted_url:
            print(f"{name}: {hosted_url}")

    preview = content.markdown_content or content.text_content or content.html_content
    if preview:
        print("\n--- Extracted content preview ---")
        print(preview[:preview_chars])
    else:
        print("\nNo inline content returned (check hosted URLs above).")
    return 0


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass
    parser = argparse.ArgumentParser(description="Verify a real Olostep scrape.")
    parser.add_argument("url", nargs="?", default="https://example.com")
    parser.add_argument(
        "--format",
        action="append",
        dest="formats",
        metavar="FORMAT",
        help="html|markdown|text|json|raw_pdf|screenshot (repeatable)",
    )
    parser.add_argument("--preview-chars", type=int, default=500)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        return asyncio.run(
            run(args.url, args.formats or ["markdown", "html", "text"], args.preview_chars)
        )
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except OlostepError as exc:
        print(f"Olostep scrape failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
