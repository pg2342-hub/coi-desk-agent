"""The synthetic book of insureds and their policies."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=1)
def load_book() -> dict:
    return json.loads((DATA / "book.json").read_text(encoding="utf-8"))


def insured(insured_id: str | None) -> dict | None:
    if not insured_id:
        return None
    for i in load_book()["insureds"]:
        if i["id"] == insured_id:
            return i
    return None
