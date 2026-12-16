# /// script
# requires-python = ">=3.12"
# dependencies = ["httpx>=0.28"]
# ///
"""Test board names against the public Greenhouse, Lever and Ashby job feeds."""

import argparse
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx

FEEDS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}",
}


def summary(source: str, job: dict) -> tuple[str, str, str]:
    """Title, locations and engagement type."""
    if source == "greenhouse":
        return job["title"], (job.get("location") or {}).get("name") or "", ""
    if source == "lever":
        info = job.get("categories") or {}
        places = info.get("allLocations") or [info.get("location") or ""]
        return job["text"], " / ".join(places), info.get("commitment") or ""
    places = [job.get("location") or "", *(p["location"] for p in job.get("secondaryLocations") or [])]
    return job["title"], " / ".join(places), job.get("employmentType") or ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boards", nargs="+")
    parser.add_argument("--title", default=".", help="regular expression for job titles you want")
    args = parser.parse_args()
    wanted = re.compile(args.title, re.IGNORECASE)
    failures: Counter[str] = Counter()

    with httpx.Client(timeout=40) as client:

        def check(target):
            source, board = target
            try:
                response = client.get(FEEDS[source].format(board))
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPStatusError as error:
                failures[f"HTTP {error.response.status_code}"] += 1
                return None
            except (httpx.HTTPError, ValueError) as error:
                failures[f"{type(error).__name__}: {error}"] += 1
                return None
            jobs = data if isinstance(data, list) else data.get("jobs", [])
            matches = [s for s in (summary(source, job) for job in jobs) if wanted.search(s[0])]
            contracts = sum("contract" in f"{title} {kind}".lower() for title, _, kind in matches)
            return source, board, len(jobs), matches, contracts

        targets = [(source, board) for board in dict.fromkeys(args.boards) for source in FEEDS]
        with ThreadPoolExecutor(8) as pool:
            results = [r for r in pool.map(check, targets) if r and r[2]]

    for source, board, total, matches, contracts in sorted(results, key=lambda r: (-r[4], -len(r[3]))):
        print(f"{source}/{board}: {total} jobs, {len(matches)} matching, {contracts} contract")
        places = Counter(place[:70] for _, place, _ in matches)
        for place, count in places.most_common(4):
            print(f"    {count} x {place}")
    print(f"\n{len(results)} boards with jobs, from {len(targets)} checks.")
    print("HTTP 404 means no such board, which is normal. Other failures:")
    print("   ", {k: v for k, v in failures.items() if k != "HTTP 404"} or "none")


if __name__ == "__main__":
    main()
