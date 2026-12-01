"""Verify every LeetCode problem in the curriculum exists, is free (not premium) and has
the stated title and difficulty. Uses LeetCode's public GraphQL endpoint (no login)."""

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from planner.data.curriculum import TOPICS  # noqa: E402

QUERY = "query q($s:String!){question(titleSlug:$s){title difficulty isPaidOnly}}"


def fetch(slug: str) -> tuple[str, dict | None]:
    # curl uses the system certificate store, which works on every macOS Python install.
    body = json.dumps({"query": QUERY, "variables": {"s": slug}})
    command = [
        "curl", "-s", "--max-time", "20", "-X", "POST", "https://leetcode.com/graphql",
        "-H", "Content-Type: application/json", "-H", "Referer: https://leetcode.com", "-A", "Mozilla/5.0",
        "--data-binary", body,
    ]
    for attempt in range(3):
        try:
            output = subprocess.run(command, capture_output=True, text=True, check=True, timeout=30).stdout
            return slug, json.loads(output)["data"]["question"]
        except Exception:  # noqa: BLE001
            time.sleep(1 + attempt)
    return slug, {"error": True}


problems: dict[str, tuple[str, str]] = {}
for topic in TOPICS:
    for _kind, _title, _minutes, _priority, links in topic["tasks"]:
        for link in links:
            if "/problems/" in link["url"]:
                slug = link["url"].rstrip("/").split("/")[-1]
                problems[slug] = (link["title"], link["difficulty"])

with ThreadPoolExecutor(6) as pool:
    results = dict(pool.map(fetch, sorted(problems)))

bad = 0
for slug, (title, difficulty) in sorted(problems.items()):
    info = results.get(slug)
    if not info or info.get("error"):
        print(f"MISSING  {slug}")
        bad += 1
    elif info["isPaidOnly"]:
        print(f"PREMIUM  {slug}")
        bad += 1
    elif info["title"] != title or info["difficulty"] != difficulty:
        print(f"MISMATCH {slug}: ours=({title}, {difficulty}) leetcode=({info['title']}, {info['difficulty']})")
        bad += 1
print(f"{len(problems) - bad}/{len(problems)} LeetCode problems verified (free, correct title and difficulty)")
sys.exit(1 if bad else 0)
