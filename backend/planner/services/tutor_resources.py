"""Topic and link retrieval. The built-in library never needs a network connection."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import zip_longest
from math import log

from ..data.curriculum import ALL_TOPICS, link

# More in-depth readings than a roadmap card can reasonably show.
FURTHER_READING = {
    "sliding-window": [link("Sliding windows and two pointers, with practice problems", "https://usaco.guide/silver/two-pointers", "USACO Guide")],
    "graphs-advanced-1": [link("Dijkstra: correctness and path reconstruction", "https://cp-algorithms.com/graph/dijkstra.html", "CP-Algorithms")],
    "os-synchronization": [link("Locks: mutual exclusion and fairness", "https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf", "OSTEP")],
    "binary-search": [link("Binary search: invariants and arbitrary predicates", "https://cp-algorithms.com/num_methods/binary_search.html", "CP-Algorithms")],
    "graphs-traversal": [
        link("Breadth-first search: implementation and applications", "https://cp-algorithms.com/graph/breadth-first-search.html", "CP-Algorithms"),
        link("Depth-first search: implementation and applications", "https://cp-algorithms.com/graph/depth-first-search.html", "CP-Algorithms"),
    ],
    "dp-1d": [link("Dynamic programming: memoization and tabulation", "https://cp-algorithms.com/dynamic_programming/intro-to-dp.html", "CP-Algorithms")],
    "dbms-advanced-sql": [link("Joins between tables, with worked examples", "https://www.postgresql.org/docs/current/tutorial-join.html", "PostgreSQL")],
    "java-collections": [link("HashMap: semantics, performance and iteration", "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/HashMap.html", "Oracle")],
    "java-concurrency-2": [link("CompletableFuture API and dependent stages", "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/CompletableFuture.html", "Oracle")],
    "patterns-behavioral": [link("Strategy: structure, examples and trade-offs", "https://refactoring.guru/design-patterns/strategy", "Refactoring.Guru")],
    "rag": [link("Vector search with pgvector: distances and indexes", "https://github.com/pgvector/pgvector", "pgvector")],
    "behavioral-star": [link("Preparing stories for behavioral interviews", "https://www.techinterviewhandbook.org/behavioral-interview/", "Tech Interview Handbook")],
}

_STOP = set("a about additional advanced all also am an and another answer answers any are as at basics be beginner best between by can concept concepts could detailed detail details difference do does doubt doubts explain explained extended extra find for free from further get give go guide guides help how i if in into is it its learn learning link links me more my need of on or please practice problems question questions reading recommend related resource resources show some step study teach tell than that the their them these this to topic topics tutorial tutorials understand us use want what when where which with work works would you your example examples have solve solving problem worked practical again simpler well real world".split())
_ALIASES = {"oop": "oops", "dp": "dynamic programming", "tcpip": "tcp ip", "llms": "llm", "rags": "rag", "indices": "index", "indexes": "index", "db": "database", "dijkstras": "dijkstra"}


def _words(text: str) -> set[str]:
    result = set()
    normalized = re.sub(r"\boperating systems?\b", "os", text.casefold())
    normalized = re.sub(r"\bcomputer networks?\b", "cn", normalized)
    normalized = re.sub(r"\bobject[ -]oriented programming\b", "oops", normalized)
    for word in re.findall(r"[a-z0-9]+", normalized):
        if len(word) < 2 or word in _STOP:
            continue
        if word in _ALIASES:
            result.update(_ALIASES[word].split())
        elif len(word) > 4 and word.endswith("s") and not word.endswith(("ss", "os", "us")):
            result.add(word[:-1])
        else:
            result.add(word)
    return result


@dataclass
class Entry:
    topic: dict
    title_words: set[str]
    detail_words: set[str]
    links: list[dict]


@lru_cache(maxsize=1)
def _index():
    entries, counts = [], Counter()
    # Both stacks: a Java question finds Java topics, a Django question finds Django topics.
    for topic in ALL_TOPICS:
        title = _words(topic["name"] + " " + topic["slug"])
        links = [{**item, "kind": kind} for kind, items in (
            ("Further reading", FURTHER_READING.get(topic["slug"], [])),
            ("Guide", topic["resources"]), ("Practice", topic["practice"]),
        ) for item in items]
        detail = _words(topic["summary"])
        for _, task_title, _, _, items in topic["tasks"]:
            detail.update(_words(task_title))
            links.extend({**item, "kind": "Practice" if item.get("difficulty") else "Resource"} for item in items)
        for item in links:
            detail.update(_words(item["title"]))
        counts.update(title | detail)
        entries.append(Entry(topic, title, detail, links))
    # Rare terms such as 'deadlock' distinguish a topic better than 'Java'.
    weights = {word: 1 + log((1 + len(entries)) / (1 + count)) for word, count in counts.items()}
    return entries, weights


def library(query: str, limit: int = 10) -> dict:
    terms = _words(query)
    entries, weights = _index()
    ranked = []
    for entry in entries:
        title = entry.title_words & terms
        detail = (entry.detail_words & terms) - title
        score = 4 * sum(weights[t] for t in title) + sum(weights[t] for t in detail)
        # A named problem (e.g. Two Sum) is more specific than the general topic
        # whose name happens to contain both words (Two Pointers & Prefix Sums).
        for item in entry.links:
            if item.get("difficulty"):
                words = _words(item["title"])
                if words and words <= terms:
                    score += 6 * sum(weights[t] for t in words)
                    break
        if score:
            ranked.append((score, entry))
    ranked.sort(key=lambda pair: -pair[0])
    selected = [entry for score, entry in ranked[:3] if score >= ranked[0][0] * 0.55]
    groups, topics = [], []
    for entry in selected:
        topic = entry.topic
        topics.append({"name": topic["name"], "summary": topic["summary"]})
        items = sorted(entry.links, key=lambda item: -sum(weights[t] for t in _words(item["title"]) & terms if t in weights))
        groups.append(items)
    # Interleave matching topics rather than letting a long problem set fill the whole list.
    resources, seen = [], set()
    for row in zip_longest(*groups):
        for item in row:
            if item and item["url"].startswith("https://") and item["url"] not in seen:
                seen.add(item["url"])
                resources.append(item)
                if len(resources) == limit:
                    return {"topics": topics, "resources": resources}
    return {"topics": topics, "resources": resources}
