from __future__ import annotations

from enum import Enum
from typing import Any


class JobStatus(str, Enum):
    AWAITING_UPLOAD = "AWAITING_UPLOAD"
    UPLOADED = "UPLOADED"
    EXTRACTING = "EXTRACTING"
    PII_ANALYSIS = "PII_ANALYSIS"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"


def job_key(job_id: str) -> dict[str, str]:
    return {"jobId": job_id}


def sanitize_filename(name: str, max_len: int = 200) -> str:
    base = name.replace("\\", "/").split("/")[-1]
    safe = "".join(c for c in base if c.isalnum() or c in "._-")
    return (safe or "document")[:max_len]


def pii_summary_from_entities(entities: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for e in entities:
        t = e.get("Type", "UNKNOWN")
        counts[t] = counts.get(t, 0) + 1
    return {"entityTypeCounts": counts, "entityCount": len(entities)}
