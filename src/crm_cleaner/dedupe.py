"""Duplicate detection and merging.

Two contacts are considered the same person when they share a normalised
email, or a normalised phone number plus the same last name. Matching is
transitive (A~B and B~C puts A, B and C in one group) using union-find.
"""

from __future__ import annotations

from collections import defaultdict


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def _keys(row: dict[str, str]) -> list[str]:
    keys = []
    if row.get("email"):
        keys.append("email:" + row["email"])
    if row.get("phone") and row.get("last_name"):
        keys.append(f"phone:{row['phone']}|{row['last_name'].lower()}")
    return keys


def group_duplicates(rows: list[dict[str, str]]) -> list[list[int]]:
    """Return groups of row indexes that refer to the same contact (input order kept)."""
    uf = _UnionFind(len(rows))
    first_seen: dict[str, int] = {}
    for i, row in enumerate(rows):
        for key in _keys(row):
            if key in first_seen:
                uf.union(first_seen[key], i)
            else:
                first_seen[key] = i
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(rows)):
        groups[uf.find(i)].append(i)
    return sorted(groups.values(), key=lambda g: g[0])


def _completeness(row: dict[str, str]) -> int:
    return sum(1 for v in row.values() if v)


def merge_group(rows: list[dict[str, str]], date_field: str = "updated_at") -> dict[str, str]:
    """Merge duplicates into one record.

    The "survivor" is the most recently updated row (ISO dates sort as
    strings), falling back to the most complete row. Empty fields on the
    survivor are then filled from the other rows, newest first.
    """
    ordered = sorted(rows, key=lambda r: (r.get(date_field, ""), _completeness(r)), reverse=True)
    merged = dict(ordered[0])
    for other in ordered[1:]:
        for key, value in other.items():
            if value and not merged.get(key):
                merged[key] = value
    return merged


def dedupe(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[list[int]]]:
    """Return (merged_rows, duplicate_groups) where groups only lists groups of size > 1."""
    groups = group_duplicates(rows)
    merged = [merge_group([rows[i] for i in g]) for g in groups]
    return merged, [g for g in groups if len(g) > 1]
