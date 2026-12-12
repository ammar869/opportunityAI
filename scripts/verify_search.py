"""One-off verification: perform a real Olostep search.

Usage (from the project root, after setting OLOSTEP_API_KEY in ``.env``)::

    uv run python scripts/verify_search.py "fully funded scholarships in Germany" --limit 5

Exit codes: 0 = search succeeded, 2 = API key not configured, 1 = other failure.
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import ConfigurationError, get_settings
from app.services.olostep_service import OlostepError, OlostepService


async def run(query: str, limit: int) -> int:
    async with OlostepService(get_settings()) as service:
        result = await service.create_search(query, limit=limit)
    print(f"Search ID:        {result.id}")
    print(f"Query:            {result.query or query}")
    print(f"Credits consumed: {result.credits_consumed}")
    print(f"Links returned:   {len(result.result.links)}")
    for index, link in enumerate(result.result.links, start=1):
        print(f"\n{index}. {link.title or '(no title)'}")
        print(f"   {link.url}")
        if link.description:
            print(f"   {link.description[:200]}")
    return 0


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass
    parser = argparse.ArgumentParser(description="Verify a real Olostep search.")
    parser.add_argument("query", nargs="?", default="fully funded scholarships in Germany 2026")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    try:
        return asyncio.run(run(args.query, args.limit))
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except OlostepError as exc:
        print(f"Olostep search failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
