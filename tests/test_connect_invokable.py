import json

import connect_invokable.app as connect_app


def test_connect_handler_creates_job(mocked_aws):
    event = {
        "Details": {
            "Parameters": {
                "filename": "letter.pdf",
                "caseId": "CASE-42",
            }
        }
    }
    out = connect_app.handler(event, None)
    assert out["statusCode"] == 200
    body = json.loads(out["body"])
    assert "jobId" in body
    assert body["correlationId"] == "CASE-42"
    assert "uploads/" in body["s3Key"]
