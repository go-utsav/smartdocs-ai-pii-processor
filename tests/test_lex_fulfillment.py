import lex_fulfillment.app as lex_app


def test_lex_fulfillment_returns_messages(mocked_aws):
    event = {
        "sessionState": {
            "intent": {
                "name": "CreateDocumentJob",
                "slots": {
                    "filename": {
                        "value": {
                            "interpretedValue": "note.pdf",
                            "originalValue": "note.pdf",
                        }
                    }
                },
            }
        }
    }
    out = lex_app.handler(event, None)
    assert "sessionState" in out
    assert out["sessionState"]["intent"]["state"] == "Fulfilled"
    msgs = out.get("messages") or []
    assert any("uploadUrl=" in (m.get("content") or "") for m in msgs)
