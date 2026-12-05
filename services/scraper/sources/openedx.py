"""
Generic Open edX course-list adapter.

edx.org is not special: every Open edX install exposes
`/api/courses/v1/courses/` with the same response envelope and the same field
names (verified identical between courses.edx.org and
openlearninglibrary.mit.edu). So this is one adapter with a table of sites, not
one module per platform.

The endpoint is public and needs no credentials, but it is slow -- a page of
100 takes 15-35 seconds server-side -- so pages are fetched in a small thread
pool and the whole thing belongs in a nightly job, never on a request path.

How to run:
$    python -m services.scraper.sources.openedx --site edx --out data/edx.ndjson
"""

import argparse
import json
import logging
import sys
import time

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

import requests

logger = logging.getLogger(__name__)

# Every Open edX install that speaks /api/courses/v1/. Add a row, get a source.
SITES = {
    "edx": "https://courses.edx.org",
    "mit-oll": "https://openlearninglibrary.mit.edu",
}

# The API caps page_size at 100 regardless of what you ask for.
PAGE_SIZE = 100

# Each request already blocks for 15-35s, which is politeness enough; the pool
# just stops us waiting serially for 376 of them.
WORKERS = 4

USER_AGENT = "classophile/0.2 (+https://github.com/lanterno/ocw-tracker)"
TIMEOUT = 180
RETRIES = 3


def is_archived(course: dict, now: Optional[datetime] = None) -> bool:
    """A course is archived once its end date has passed.

    `end` is nullable: self-paced courses that never end have `end: None`, and
    those are emphatically not archived. An unparseable date is treated as not
    archived -- better to keep a course we're unsure about than to silently
    drop it.
    """
    end = course.get("end")
    if not end:
        return False
    now = now or datetime.now(timezone.utc)
    try:
        parsed = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        logger.warning("Unparseable end date %r on %s", end, course.get("id"))
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed < now


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return session


def fetch_page(session: requests.Session, base_url: str, page: int) -> dict:
    """Fetch one page, retrying on timeout and 5xx."""
    url = f"{base_url}/api/courses/v1/courses/"
    params = {"page": page, "page_size": PAGE_SIZE}
    for attempt in range(1, RETRIES + 1):
        try:
            response = session.get(url, params=params, timeout=TIMEOUT)
            if response.status_code >= 500:
                raise requests.HTTPError(f"{response.status_code} from upstream")
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError) as exc:
            if attempt == RETRIES:
                raise
            backoff = 5 * attempt
            logger.warning(
                "page %s failed (%s), retry %s/%s in %ss",
                page,
                exc,
                attempt,
                RETRIES,
                backoff,
            )
            time.sleep(backoff)
    raise RuntimeError("unreachable")


def iter_courses(
    site: str, include_archived: bool = False, max_pages: Optional[int] = None
) -> Iterator[dict]:
    """Yield every course the site will show us, newest page first.

    Each record is the upstream dict plus `source` and `fetched_at`, so the
    provenance travels with the data and the raw payload stays intact.
    """
    base_url = SITES[site]
    session = _session()

    first = fetch_page(session, base_url, 1)
    total_pages = first["pagination"]["num_pages"]
    if max_pages:
        total_pages = min(total_pages, max_pages)
    logger.info(
        "%s: %s courses across %s pages",
        site,
        first["pagination"]["count"],
        total_pages,
    )

    def emit(payload: dict) -> Iterator[dict]:
        for course in payload["results"]:
            if not include_archived and is_archived(course):
                continue
            yield {
                **course,
                "source": site,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
            }

    yield from emit(first)

    remaining = range(2, total_pages + 1)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        # imap-style: keeps memory flat and preserves page order in the output.
        for payload in pool.map(lambda p: fetch_page(session, base_url, p), remaining):
            yield from emit(payload)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", choices=sorted(SITES), default="edx")
    parser.add_argument("--out", type=Path, required=True, help="NDJSON output path")
    parser.add_argument(
        "--include-archived",
        action="store_true",
        help="keep courses whose end date has passed (excluded by default)",
    )
    parser.add_argument("--max-pages", type=int, help="stop early; for smoke tests")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler()],
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    kept = 0

    with args.out.open("w") as handle:
        for course in iter_courses(
            args.site,
            include_archived=args.include_archived,
            max_pages=args.max_pages,
        ):
            handle.write(json.dumps(course) + "\n")
            kept += 1
            if kept % 1000 == 0:
                logger.info("%s courses written", kept)

    logger.info(
        "done: %s courses -> %s in %.1f minutes",
        kept,
        args.out,
        (time.monotonic() - started) / 60,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
