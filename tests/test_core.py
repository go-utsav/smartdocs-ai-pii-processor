from core.models import pii_summary_from_entities, sanitize_filename
from core.pii import redact_text
from core.textract import blocks_to_text


def test_sanitize_filename():
    assert sanitize_filename("../../secret.pdf") == "secret.pdf"
    assert sanitize_filename("a" * 300) == "a" * 200


def test_blocks_to_text():
    blocks = [
        {"BlockType": "LINE", "Text": "Hello"},
        {"BlockType": "WORD", "Text": "skip"},
        {"BlockType": "LINE", "Text": "World"},
    ]
    assert blocks_to_text(blocks) == "Hello\nWorld"


def test_redact_and_summary():
    text = "Contact jane@example.com today"
    entities = [
        {"Type": "EMAIL", "BeginOffset": 8, "EndOffset": 25, "Score": 0.99},
    ]
    assert "[REDACTED]" in redact_text(text, entities)
    s = pii_summary_from_entities(entities)
    assert s["entityCount"] == 1
    assert s["entityTypeCounts"]["EMAIL"] == 1
