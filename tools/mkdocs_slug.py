"""Shared heading slugifier for MkDocs and Obsidian link conversion."""

from __future__ import annotations

import re
import unicodedata


def slugify(value: str, separator: str = "-") -> str:
    normalized = unicodedata.normalize("NFKC", value).strip().lower()
    normalized = re.sub(r"[`*_~]", "", normalized)
    normalized = re.sub(r"[^\w]+", separator, normalized, flags=re.UNICODE)
    if separator:
        normalized = re.sub(
            f"{re.escape(separator)}+",
            separator,
            normalized,
        )
        normalized = normalized.strip(separator)
    return normalized
