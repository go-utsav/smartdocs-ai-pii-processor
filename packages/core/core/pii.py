from __future__ import annotations

from typing import Any


def redact_text(text: str, entities: list[dict[str, Any]], mask: str = "[REDACTED]") -> str:
    """Replace PII spans with mask; uses BeginOffset/EndOffset from Comprehend."""
    spans: list[tuple[int, int]] = []
    for e in entities:
        m = e.get("BeginOffset")
        n = e.get("EndOffset")
        if m is None or n is None:
            continue
        spans.append((int(m), int(n)))
    spans.sort(key=lambda x: x[0])
    out: list[str] = []
    cursor = 0
    for start, end in spans:
        if start < cursor:
            continue
        out.append(text[cursor:start])
        out.append(mask)
        cursor = max(cursor, end)
    out.append(text[cursor:])
    return "".join(out)


def entities_for_audit(entities: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Strip raw text from entities for safer persistence."""
    safe: list[dict[str, Any]] = []
    for e in entities:
        safe.append(
            {
                "Type": e.get("Type"),
                "Score": e.get("Score"),
                "BeginOffset": e.get("BeginOffset"),
                "EndOffset": e.get("EndOffset"),
            }
        )
    return safe
