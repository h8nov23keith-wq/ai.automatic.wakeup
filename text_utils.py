from __future__ import annotations

import re
import unicodedata


from typing import Optional


def compact(value: Optional[str], default: str = "要確認") -> str:
    value = (value or "").strip()
    return value if value else default


def split_items(value: Optional[str]) -> list[str]:
    if not value:
        return []
    parts = re.split(r"[\n,、;；・]+", value)
    return [p.strip(" -\t") for p in parts if p.strip(" -\t")]


def safe_slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).strip()
    normalized = re.sub(r"[\\/:*?\"<>|#%&{}$!@+=`~\s]+", "_", normalized)
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    return normalized[:80] or "case"
