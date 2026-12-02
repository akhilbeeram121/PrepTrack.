"""One interview-question catalog: curated candidate reports plus company-tagged problems.

* Curated reports (``data/interview_bank.py``) each cite one inspectable source and make
  no frequency claim.
* Company-tagged problems come from a public community dataset that
  ``manage.py import_question_dataset`` downloads to this computer. Their "expected"
  score is a recency-weighted frequency: last 30 days x4, 3 months x3, 6 months x2 and
  all time x1, divided by 10 (0-100, per company; the best company wins overall).

Every selection here is deterministic and independent of solved state, so ticking a
question never reshuffles a daily or weekly assignment.

Topic slugs in the data are canonical (Python stack). A Java-stack view maps every topic
to its Java counterpart (``curriculum.stack_slug``); question keys never change, so a
solved question stays solved in both views.
"""
from __future__ import annotations

import json
import logging
import math
import re
from collections import Counter
from threading import Lock
from urllib.parse import urlsplit

from django.conf import settings

from ..data.curriculum import ALL_TOPICS, stack_of, stack_slug
from ..data.interview_bank import BANK, COMPANIES, MIXED, TOPIC_INFO, TRACK_LABELS
from ..data.topic_reading import BY_TOPIC

log = logging.getLogger(__name__)

DATASET_NAME = "liquidslr/leetcode-company-wise-problems"
DATASET_REPO = "https://github.com/" + DATASET_NAME
RAW_BASE = "https://raw.githubusercontent.com/" + DATASET_NAME + "/main/"
IMPORT_COMMAND = "backend/.venv/bin/python backend/manage.py import_question_dataset"
# Window -> (file in each company folder, weight in the expected score).
WINDOWS = {"30d": ("1. Thirty Days.csv", 4), "3m": ("2. Three Months.csv", 3),
           "6m": ("3. Six Months.csv", 2), "all": ("5. All.csv", 1)}
RECENCY = {"30d": "Asked in the last 30 days", "3m": "Asked in the last 3 months",
           "6m": "Asked in the last 6 months", "older": "Asked more than 6 months ago"}
DIFFICULTIES = ("Easy", "Medium", "Hard")
SORTS = ("company", "topic", "expected", "difficulty", "title")
ORDER = {t["slug"]: i for i, t in enumerate(ALL_TOPICS)}
COMPANY_RANK = {c: i for i, c in enumerate(COMPANIES)}
LEVEL_RANK = {d: i for i, d in enumerate(DIFFICULTIES)}
SITES = {"geeksforgeeks.org": "GeeksforGeeks", "hellointerview.com": "Hello Interview",
         "datalemur.com": "DataLemur", "leetcode.com": "LeetCode"}
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# LeetCode tags -> roadmap topics. The first matching rule is the primary topic and every
# matching rule is an applicable topic. Specific techniques come before broad ones.
TAG_RULES = (
    ("dbms-advanced-sql", {"Database"}),
    ("python-concurrency", {"Concurrency"}),
    ("os-filesystems-linux", {"Shell"}),
    ("bst-tries", {"Trie", "Binary Search Tree", "Suffix Tree", "Aho–Corasick Algorithm"}),
    ("advanced-ds", {"Segment Tree", "Binary Indexed Tree", "Ordered Set", "Treap", "Sqrt Decomposition",
                     "Range Minimum/Maximum Query", "Binary Lifting", "Persistent Data Structure", "Splay Tree",
                     "K-D Tree", "Cartesian Tree", "Suffix Array", "Suffix Automaton"}),
    ("graphs-advanced-2", {"Strongly Connected Component", "Kosaraju's Algorithm", "Tarjan's SCC Algorithm",
                           "Eulerian Circuit", "Eulerian Path", "Eulerian Graph", "Semi-Eulerian Graph",
                           "Biconnected Component", "Bridge (Graph)", "Articulation Point", "Floyd–Warshall Algorithm",
                           "Bellman–Ford Algorithm", "Flow Network", "Maximum Flow", "Minimum Cut", "Minimum-Cost Flow",
                           "Matching (Graph)", "Maximum Matching", "Bipartite Graph", "Hamiltonian Path",
                           "Edmonds–Karp Algorithm", "Dinic's Algorithm", "Push-Relabel Algorithm", "MPM Algorithm",
                           "Hungarian Algorithm", "Successive Shortest Path Algorithm", "Planar Graph",
                           "Graph Coloring", "K Shortest Path"}),
    ("graphs-advanced-1", {"Union-Find", "Shortest Path", "Dijkstra's Algorithm", "Minimum Spanning Tree",
                           "Prim's Algorithm", "Kruskal's Algorithm", "Borůvka's Algorithm", "0-1 BFS", "A* Search",
                           "Heuristic Search", "Bidirectional Search"}),
    ("graphs-traversal", {"Topological Sort", "Directed Acyclic Graph", "Graph Theory"}),
    ("sliding-window", {"Sliding Window"}),
    ("heaps", {"Heap (Priority Queue)", "Heap", "Quickselect", "Data Stream"}),
    ("stack-monotonic", {"Monotonic Stack", "Monotonic Queue", "Stack", "Bracket Sequences", "Queue"}),
    ("linked-list", {"Linked List", "Doubly-Linked List", "Floyd's Cycle Finding Algorithm"}),
    ("backtracking", {"Backtracking", "Algorithm X", "Dancing Links", "Meet in the Middle"}),
    ("dp", {"Dynamic Programming", "Memoization", "Knapsack Problem", "0-1 Knapsack", "Complete Knapsack",
            "Mixed Knapsack", "DP on Trees", "Longest Increasing Subsequence", "Longest Common Subsequence", "Bitmask"}),
    ("binary-trees", {"Binary Tree", "Tree", "Lowest Common Ancestor"}),
    ("binary-search", {"Binary Search", "Ternary Search"}),
    ("two-pointers-prefix", {"Two Pointers", "Prefix Sum"}),
    ("bits-math", {"Bit Manipulation", "Math", "Geometry", "Number Theory", "Combinatorics", "Game Theory", "Minimax",
                   "Zero-Sum Game", "Impartial Game", "Nim Game", "Sprague–Grundy Theorem", "Probability and Statistics",
                   "Brainteaser", "Greatest Common Divisor", "Euclidean Algorithm", "Extended Euclidean Algorithm",
                   "Bézout's Lemma", "Prime Factorization", "Primality Test", "Prime Number Sieve", "Sieve Theory",
                   "Least Common Multiple", "Fermat's Little Theorem", "Euler's Totient Function", "Euler's Theorem",
                   "Inclusion-Exclusion Principle", "Pigeonhole Principle", "Linear Algebra", "Newton's Method",
                   "Polygons", "Convex Hull", "Triangulation", "Minimum Enclosing Circle", "Randomized",
                   "Reservoir Sampling", "Rejection Sampling"}),
    ("intervals-greedy", {"Greedy", "Sorting", "Sweep Line", "Merge Sort", "Counting Sort", "Bucket Sort", "Radix Sort",
                          "Quicksort", "Bubble Sort", "Timsort", "Tournament Sort", "Sort",
                          "Boyer–Moore Majority Vote Algorithm"}),
    ("lld-concurrency", {"Design"}),
    ("python-iteration", {"Iterator"}),
    ("graphs-traversal", {"Breadth-First Search", "Depth-First Search"}),
    ("arrays-hashing", {"Hash Table", "Hash Function", "Rolling Hash", "String Matching", "Z Algorithm",
                        "Knuth–Morris–Pratt Algorithm", "Boyer–Moore String-Search Algorithm", "Manacher",
                        "Lyndon Factorization", "Lexicographically Minimal String Rotation", "Counting", "Matrix",
                        "String", "Array", "Simulation", "Enumeration", "Brute-Force Search", "Recursion",
                        "Divide and Conquer", "Interactive"}),
)
_DP_2D = {"Matrix", "Knapsack Problem", "0-1 Knapsack", "Complete Knapsack", "Mixed Knapsack", "Longest Common Subsequence"}
_DP_ADVANCED = {"Bitmask", "DP on Trees"}


def map_tags(tags: list[str], difficulty: str) -> list[str]:
    """Ordered roadmap topics for a tagged problem (primary first)."""
    present = set(tags)
    slugs: list[str] = []
    for slug, names in TAG_RULES:
        if not present & names:
            continue
        if slug == "dp":
            slug = "dp-advanced" if difficulty == "Hard" or present & _DP_ADVANCED else "dp-2d" if present & _DP_2D else "dp-1d"
        elif slug == "dbms-advanced-sql" and difficulty == "Easy":
            slug = "dbms-sql-basics"
        if slug not in slugs:
            slugs.append(slug)
    # Untagged problems still count as company-tagged practice.
    return slugs or ["mixed-company"]


def _site(url: str) -> str:
    host = urlsplit(url).hostname or ""
    return next((name for domain, name in SITES.items() if host == domain or host.endswith("." + domain)), host)


def _common(primary: str) -> dict:
    info = TOPIC_INFO[primary]
    return {"topic_slug": primary, "topic": info["name"], "category": TRACK_LABELS[info["track"]],
            "track": info["track"], "gfg_url": BY_TOPIC.get(primary)}


def _curated(item: dict) -> dict:
    return {"key": item["key"], "title": item["title"], "url": item["source"], "site": _site(item["source"]),
            "difficulty": item["difficulty"], "origin": "report", "evidence": item["evidence"],
            "companies": list(item["companies"]), "company_scores": {}, "recency": {}, "expected": None,
            "premium": False, "topics": list(item["topics"]), "tags": [], "prompt": item["prompt"],
            "hint": item["hint"], **_common(item["topics"][0])}


def _frequency(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100:
        return None
    return float(value)


def _tagged(raw) -> dict | None:
    """Validate one dataset row again at load time; the file came from the internet."""
    if not isinstance(raw, dict):
        return None
    slug, title, level = raw.get("slug"), raw.get("title"), raw.get("difficulty")
    if not (isinstance(slug, str) and len(slug) <= 90 and _SLUG.fullmatch(slug) and isinstance(title, str)
            and 0 < len(title.strip()) <= 200 and level in DIFFICULTIES and isinstance(raw.get("companies"), dict)):
        return None
    scores, recency = {}, {}
    for company, windows in raw["companies"].items():
        if company not in COMPANY_RANK or not isinstance(windows, dict):
            continue
        freq = {w: f for w, f in ((w, _frequency(v)) for w, v in windows.items() if w in WINDOWS) if f is not None}
        if freq:
            scores[company] = round(sum(WINDOWS[w][1] * f for w, f in freq.items()) / 10, 1)
            recency[company] = next((w for w in ("30d", "3m", "6m") if w in freq), "older")
    if not scores:
        return None
    tags = [t for t in raw.get("tags", []) if isinstance(t, str) and 0 < len(t) <= 40][:12] if isinstance(raw.get("tags"), list) else []
    topics = map_tags(tags, level)
    return {"key": "lc-" + slug, "title": " ".join(title.split()), "url": f"https://leetcode.com/problems/{slug}/",
            "site": "LeetCode", "difficulty": level, "origin": "tagged", "evidence": "Company-tagged problem (community dataset)",
            "companies": sorted(scores, key=lambda c: (-scores[c], COMPANY_RANK[c])), "company_scores": scores,
            "recency": recency, "expected": max(scores.values()),
            "premium": raw["premium"] if isinstance(raw.get("premium"), bool) else None,
            "topics": topics, "tags": tags, "prompt": None, "hint": None, **_common(topics[0])}


def _sort_key(item: dict) -> tuple:
    return ORDER.get(item["topic_slug"], 999), -(item["expected"] or 0), item["title"].casefold(), item["key"]


def _remap(item: dict, stack: str) -> dict:
    topics = list(dict.fromkeys(stack_slug(slug, stack) for slug in item["topics"]))
    return item if topics == item["topics"] else {**item, "topics": topics, **_common(topics[0])}


_lock = Lock()
# Replaced as a whole (never mutated in place) so concurrent readers always see one version.
_current: dict = {"signature": None}


def _signature() -> tuple:
    path = settings.PREPTRACK_DATASET_PATH
    try:
        stat = path.stat()
        return str(path), stat.st_mtime_ns, stat.st_size
    except OSError:
        return str(path), None, None


def _load() -> dict:
    global _current
    signature = _signature()
    state = _current
    if state["signature"] == signature:
        return state
    with _lock:
        if _current["signature"] == signature:
            return _current
        items = [_curated(item) for item in BANK]
        dataset = {"installed": False, "imported_at": None, "problems": 0, "premium_checked": False,
                   "source_url": DATASET_REPO, "source_name": DATASET_NAME, "command": IMPORT_COMMAND}
        if signature[1] is not None:
            try:
                raw = json.loads(settings.PREPTRACK_DATASET_PATH.read_text(encoding="utf-8"))
                rows = raw.get("problems") if isinstance(raw, dict) else None
                tagged = [t for t in map(_tagged, rows if isinstance(rows, list) else []) if t]
                unique = list({t["key"]: t for t in tagged}.values())
                items.extend(unique)
                dataset.update(installed=bool(unique), problems=len(unique),
                               imported_at=raw.get("imported_at") if isinstance(raw.get("imported_at"), str) else None,
                               premium_checked=raw.get("premium_checked") is True)
            except (OSError, ValueError, RecursionError, AttributeError) as exc:
                log.warning("Ignoring unreadable question dataset %s: %s", settings.PREPTRACK_DATASET_PATH, exc)
        items.sort(key=_sort_key)
        _current = {"signature": signature, "items": items, "dataset": dataset, "stacks": {}}
        return _current


def _view(stack: str) -> dict:
    """The catalog as one stack sees it; built once per dataset version."""
    state = _load()
    stack = stack_of(stack)
    view = state["stacks"].get(stack)
    if view is None:
        items = state["items"] if stack == "python" else sorted((_remap(i, stack) for i in state["items"]), key=_sort_key)
        view = {"items": items, "by_key": {i["key"]: i for i in items}, "ranked": {}, "weekly": {}}
        state["stacks"][stack] = view
    return view


def get(key: str, stack: str = "python") -> dict | None:
    return _view(stack)["by_key"].get(key)


def dataset_info() -> dict:
    return dict(_load()["dataset"])


# --------------------------------------------------------------------------- browsing


def _score(item: dict, company: str) -> float | None:
    return item["company_scores"].get(company) if company else item["expected"]


def query(records: dict, *, stack: str = "python", company: str = "", topic: str = "", category: str = "",
          difficulty: str = "", status: str = "", origin: str = "", free: bool = False, q: str = "",
          sort: str = "company", page: int = 1, page_size: int = 40) -> dict:
    state = _load()
    items = _view(stack)["items"]
    needle = " ".join(q.casefold().split())

    def solved(item):
        return records.get(item["key"], {}).get("solved", False)

    def match(item, skip=""):
        return ((skip == "company" or not company or company in item["companies"])
                and (skip == "topic" or not topic or topic in item["topics"])
                and (skip == "category" or not category or item["category"] == category)
                and (skip == "difficulty" or not difficulty or item["difficulty"] == difficulty)
                and (not origin or item["origin"] == origin)
                and (not free or not item["premium"])
                and (not status or (status == "solved") == solved(item))
                and (not needle or needle in item["title"].casefold() or needle in item["topic"].casefold()
                     or any(needle in tag.casefold() for tag in item["tags"])))

    matched = [i for i in items if match(i)]

    def facet(skip, values):
        counts = Counter(v for i in items if match(i, skip) for v in values(i))
        return counts

    companies = facet("company", lambda i: i["companies"])
    topics = facet("topic", lambda i: i["topics"])
    categories = facet("category", lambda i: [i["category"]])
    levels = facet("difficulty", lambda i: [i["difficulty"]])

    title = lambda i: i["title"].casefold()  # noqa: E731
    if sort == "company":
        rows = [(c, i) for i in matched for c in ([company] if company else i["companies"])]
        rows.sort(key=lambda r: (COMPANY_RANK.get(r[0], 99), -(r[1]["company_scores"].get(r[0]) or -1), LEVEL_RANK[r[1]["difficulty"]], title(r[1])))
        rows = [(c, i, i["company_scores"].get(c)) for c, i in rows]
    elif sort == "topic":
        rows = [(topic or i["topic_slug"], i) for i in matched]
        rows.sort(key=lambda r: (ORDER.get(r[0], 999), -(_score(r[1], company) or -1), title(r[1])))
        rows = [(TOPIC_INFO[s]["name"], i, _score(i, company)) for s, i in rows]
    elif sort == "difficulty":
        rows = sorted(((i["difficulty"], i, _score(i, company)) for i in matched), key=lambda r: (LEVEL_RANK[r[0]], -(r[2] or -1), title(r[1])))
    elif sort == "expected":
        rows = sorted(((None, i, _score(i, company)) for i in matched), key=lambda r: (-(r[2] or -1), title(r[1])))
    else:
        rows = sorted(((None, i, _score(i, company)) for i in matched), key=lambda r: title(r[1]))

    total = len(rows)
    pages = max(1, math.ceil(total / page_size))
    page = min(max(page, 1), pages)
    blank = {"solved": False, "solution": ""}
    window = rows[(page - 1) * page_size: page * page_size]
    return {
        "items": [{**i, **records.get(i["key"], blank), "group": g, "score": s} for g, i, s in window],
        "groups": dict(Counter(g for g, _, _ in rows if g is not None)),
        "total": total, "questions": len(matched), "page": page, "pages": pages, "page_size": page_size,
        "facets": {
            "companies": [{"name": c, "count": companies[c]} for c in COMPANIES],
            "topics": [{"slug": s, "name": TOPIC_INFO[s]["name"], "category": TRACK_LABELS[TOPIC_INFO[s]["track"]],
                        "week": TOPIC_INFO[s]["week"], "count": topics[s]} for s in sorted(topics, key=lambda s: ORDER.get(s, 999)) if s in TOPIC_INFO],
            "categories": [{"name": n, "count": categories[n]} for n in TRACK_LABELS.values() if categories[n]],
            "difficulties": [{"name": d, "count": levels[d]} for d in DIFFICULTIES],
        },
        "stats": {"total": len(items), "solved": sum(1 for i in items if solved(i)),
                  "reports": sum(1 for i in items if i["origin"] == "report"),
                  "tagged": sum(1 for i in items if i["origin"] == "tagged")},
        "dataset": dict(state["dataset"]),
        "recency_labels": RECENCY,
    }


# --------------------------------------------------------------------------- assignments


def _ranked(slug: str, stack: str = "python") -> list[dict]:
    """Free problems first, then primary-topic matches, then the highest expected score."""
    view = _view(stack)
    cached = view["ranked"].get(slug)
    if cached is None:
        mixed = slug in MIXED
        pool = [i for i in view["items"] if (i["category"] == "DSA" if mixed else slug in i["topics"])]
        cached = sorted(pool, key=lambda i: (bool(i["premium"]), not mixed and i["topic_slug"] != slug, -(i["expected"] or 0), i["key"]))
        view["ranked"][slug] = cached
    return cached


def pool_size(slug: str, stack: str = "python") -> int:
    return len(_ranked(slug, stack))


def daily_picks(slug: str, rotation: int, used: set[str], stack: str = "python") -> list[tuple[str, dict]]:
    """One highly expected and one previously asked question, rotating day by day."""
    ranked = [i for i in _ranked(slug, stack) if i["key"] not in used]
    hot = [i for i in ranked if i["expected"]][:10]
    hot_keys = {i["key"] for i in hot}
    reports = [i for i in ranked if i["origin"] == "report"]
    rest = [i for i in ranked if i["origin"] == "tagged" and i["key"] not in hot_keys]
    picks = [("expected", hot[rotation % len(hot)])] if hot else []
    if reports and rest:
        source = reports if rotation % 2 == 0 else rest
        picks.append(("asked", source[(rotation // 2) % len(source)]))
    elif reports or rest:
        source = reports or rest
        picks.append(("asked", source[rotation % len(source)]))
        if not hot and len(source) > 1:
            picks.append(("asked", source[(rotation + 1) % len(source)]))
    return picks


def weekly_picks(topics: list[tuple[str, str]], limit: int = 16, stack: str = "python",
                 exclude: frozenset[str] = frozenset()) -> list[tuple[str, str, list[tuple[str, dict]]]]:
    """Per topic: the two highest expected scores plus up to two previously asked questions.
    ``exclude`` holds keys another set of the same week already shows; they are reused only
    when a topic has nothing else to offer."""
    view = _view(stack)
    cache_key = (tuple(topics), limit, exclude)
    if cache_key in view["weekly"]:
        return view["weekly"][cache_key]
    groups, used, count = [], set(), 0
    # Topics with the fewest candidates choose first, so overlap cannot leave them empty.
    for slug, name in sorted(topics, key=lambda t: pool_size(t[0], stack)):
        pool = [i for i in _ranked(slug, stack) if i["key"] not in used]
        ranked = [i for i in pool if i["key"] not in exclude] or pool
        hot = [i for i in ranked if i["expected"]][:2]
        hot_keys = {i["key"] for i in hot}
        asked = [i for i in ranked if i["origin"] == "report"][:2]
        asked += [i for i in ranked if i["origin"] == "tagged" and i["key"] not in hot_keys][: 2 - len(asked)]
        picks = ([("expected", i) for i in hot] + [("asked", i) for i in asked])[: max(0, limit - count)]
        if picks:
            groups.append((slug, name, picks))
            used.update(i["key"] for _, i in picks)
            count += len(picks)
    position = {slug: i for i, (slug, _) in enumerate(topics)}
    groups.sort(key=lambda g: position[g[0]])
    view["weekly"][cache_key] = groups
    return groups
