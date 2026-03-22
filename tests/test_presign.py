import json

import presign.app as presign_app


def test_presign_handler_returns_job_and_url(mocked_aws):
    event = {
        "body": json.dumps({"filename": "doc.pdf"}),
        "headers": {},
        "isBase64Encoded": False,
    }
    out = presign_app.handler(event, None)
    assert out["statusCode"] == 201
    body = json.loads(out["body"])
    assert "jobId" in body
    assert body["jobId"] in body["uploadUrl"]
    assert "uploads/" in body["s3Key"]
