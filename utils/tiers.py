"""
utils/tiers.py — helpers for Advanced Technologies and Applications echelon tier data
"""

import json
from functools import lru_cache
from pathlib import Path

TIERS_PATH = Path(__file__).parent.parent / "data" / "tiers.json"


@lru_cache(maxsize=1)
def load_tiers() -> list[dict]:
    with open(TIERS_PATH, "r") as f:
        return json.load(f)


def parse_version(v: str) -> tuple[int, int, int]:
    parts = v.split(".")
    return (int(parts[0]), int(parts[1]), int(parts[2]))


def get_tier(version: str) -> dict | None:
    """Return the tier dict for an exact version string, or None."""
    for t in load_tiers():
        if t["v"] == version:
            return t
    return None


def is_valid_echelon(version: str) -> bool:
    return get_tier(version) is not None


def compare_echelons(a: str, b: str) -> int:
    """Return negative if a < b, 0 if equal, positive if a > b."""
    av, bv = parse_version(a), parse_version(b)
    for x, y in zip(av, bv):
        if x != y:
            return x - y
    return 0


def echelon_index(version: str) -> int:
    """Return the 0-based position of this echelon in the full list."""
    tiers = load_tiers()
    for i, t in enumerate(tiers):
        if t["v"] == version:
            return i
    return -1


def all_echelons() -> list[str]:
    return [t["v"] for t in load_tiers()]


def tier_label(version: str) -> str:
    t = get_tier(version)
    return t["label"] if t else "Unknown"


def status_emoji(status: str) -> str:
    return {"ACTIVE": "🟢", "SUSPENDED": "🟡", "REVOKED": "🔴"}.get(status, "⚪")
