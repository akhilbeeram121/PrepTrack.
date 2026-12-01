"""Download FAANG company-tagged interview problems into the local question bank.

Source: the public GitHub repository liquidslr/leetcode-company-wise-problems. It has no
license file, so PrepTrack never bundles or commits it: each computer downloads the CSVs
itself for personal study, into PREPTRACK_DATASET_PATH (git-ignored).
"""
from __future__ import annotations

import csv
import io
import json
import math
import os
import re
import tempfile
import time
import urllib.request
from datetime import timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ...services import https
from ...services.question_catalog import COMPANIES, DATASET_NAME, DATASET_REPO, RAW_BASE, WINDOWS

LEVELS = {"EASY": "Easy", "MEDIUM": "Medium", "HARD": "Hard"}
LINK = re.compile(r"https://leetcode\.com/problems/([a-z0-9]+(?:-[a-z0-9]+)*)/?")
# Some files omit Topics; tags from the company's other windows still apply.
REQUIRED_COLUMNS = {"Difficulty", "Title", "Frequency", "Link"}
GRAPHQL = "https://leetcode.com/graphql"
PAID_QUERY = ('query q($skip:Int,$limit:Int){questionList(categorySlug:"",limit:$limit,skip:$skip,filters:{})'
              "{totalNum data{titleSlug isPaidOnly}}}")
USER_AGENT = "PrepTrack/1.0 (local interview study planner)"
MAX_BYTES = 8 * 1024 * 1024


class _HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise URLError(f"refused a non-HTTPS redirect to {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, *, data: bytes | None = None, headers: dict | None = None, timeout: int = 30) -> bytes:
    opener = urllib.request.build_opener(_HttpsOnly, urllib.request.HTTPSHandler(context=https.context()))
    request = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with opener.open(request, timeout=timeout) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError(f"{url} is unexpectedly large")
    return body


def parse_csv(text: str, company: str, window: str, problems: dict) -> int:
    """Merge one company/window CSV into ``problems``; malformed rows are skipped."""
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not REQUIRED_COLUMNS <= set(reader.fieldnames):
        raise ValueError(f"{company}/{window}: unexpected columns {reader.fieldnames}")
    added = 0
    for row in reader:
        match = LINK.fullmatch((row.get("Link") or "").strip())
        level = LEVELS.get((row.get("Difficulty") or "").strip().upper())
        title = " ".join((row.get("Title") or "").split())
        try:
            frequency = float(row.get("Frequency") or "nan")
        except ValueError:
            continue
        if not (match and level and title and len(title) <= 200 and len(match.group(1)) <= 90
                and math.isfinite(frequency) and 0 <= frequency <= 100):
            continue
        tags = [t.strip() for t in (row.get("Topics") or "").split(",") if 0 < len(t.strip()) <= 40][:12]
        item = problems.setdefault(match.group(1), {"slug": match.group(1), "title": title, "difficulty": level, "tags": [], "companies": {}})
        item["tags"] = sorted(set(item["tags"]) | set(tags))
        item["companies"].setdefault(company, {})[window] = round(frequency, 1)
        added += 1
    return added


def premium_flags(post=None, pause: float = 0.15) -> dict[str, bool]:
    """LeetCode marks paid-only problems in its public GraphQL problem list (100 per page)."""
    post = post or (lambda body: fetch(GRAPHQL, data=body, timeout=20, headers={
        "Content-Type": "application/json", "Referer": "https://leetcode.com"}))
    flags: dict[str, bool] = {}
    skip, total = 0, None
    while total is None or skip < total:
        body = json.dumps({"query": PAID_QUERY, "variables": {"skip": skip, "limit": 100}}).encode()
        listing = json.loads(post(body))["data"]["questionList"]
        total = min(int(listing["totalNum"]), 20000)
        page = listing["data"]
        if not page:
            break
        for question in page:
            if isinstance(question.get("titleSlug"), str) and isinstance(question.get("isPaidOnly"), bool):
                flags[question["titleSlug"]] = question["isPaidOnly"]
        skip += len(page)
        time.sleep(pause)
    return flags


def write_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".questions.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class Command(BaseCommand):
    help = "Download FAANG company-tagged interview problems for PrepTrack's question bank."

    def add_arguments(self, parser):
        parser.add_argument("--if-missing", action="store_true", help="Do nothing when the dataset already exists.")
        parser.add_argument("--if-older-than", type=int, metavar="DAYS", help="Only refresh a dataset older than DAYS days.")
        parser.add_argument("--skip-premium-check", action="store_true", help="Don't ask LeetCode which problems are paid-only.")

    def handle(self, *args, **options):
        path = Path(settings.PREPTRACK_DATASET_PATH)
        if path.exists():
            age = timezone.now().timestamp() - path.stat().st_mtime
            if options["if_missing"] or (options["if_older_than"] is not None and age < timedelta(days=options["if_older_than"]).total_seconds()):
                self.stdout.write(f"Question dataset is up to date ({path.name}).")
                return
        self.stdout.write(f"Downloading FAANG company-tagged problems from {DATASET_REPO} …")
        problems: dict[str, dict] = {}
        for company in COMPANIES:
            rows = 0
            for window, (filename, _) in WINDOWS.items():
                url = f"{RAW_BASE}{quote(company)}/{quote(filename)}"
                try:
                    rows += parse_csv(fetch(url).decode("utf-8-sig"), company, window, problems)
                except (URLError, OSError, ValueError, UnicodeDecodeError) as exc:
                    raise CommandError(f"Could not download {company} / {filename}: {exc}. Existing data was kept.") from exc
            self.stdout.write(f"  {company}: {rows} rows")
        premium_checked = False
        if not options["skip_premium_check"]:
            try:
                flags = premium_flags()
                for slug, item in problems.items():
                    if slug in flags:
                        item["premium"] = flags[slug]
                premium_checked = bool(flags)
                paid = sum(1 for item in problems.values() if item.get("premium"))
                self.stdout.write(f"  Marked {paid} paid-only LeetCode problems.")
            except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
                self.stdout.write(self.style.WARNING(f"  Skipped the paid-only check ({exc}). Problems will show without a Premium flag."))
        write_atomic(path, {
            "format": 1, "source": {"name": DATASET_NAME, "url": DATASET_REPO,
                                    "note": "Community dataset without a license file; downloaded locally for personal study."},
            "imported_at": timezone.localtime().isoformat(timespec="seconds"), "companies": list(COMPANIES),
            "windows": list(WINDOWS), "premium_checked": premium_checked,
            "problems": sorted(problems.values(), key=lambda p: p["slug"]),
        })
        self.stdout.write(self.style.SUCCESS(f"Saved {len(problems)} problems to {path}."))
