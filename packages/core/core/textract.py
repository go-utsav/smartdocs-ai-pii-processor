from __future__ import annotations

from typing import Any


def blocks_to_text(blocks: list[dict[str, Any]]) -> str:
    """Flatten LINE blocks from GetDocumentTextDetection response."""
    lines: list[str] = []
    for b in blocks:
        if b.get("BlockType") == "LINE":
            t = b.get("Text")
            if t:
                lines.append(t)
    return "\n".join(lines)
