"""Contract handler for Amazon Connect (or other orchestrators) invoking job creation.

Connect typically invokes Lambda with ``Details.Parameters`` key/value pairs.
This handler creates a DDB job row (no presigned URL — use portal or a separate API call).
"""

from __future__ import annotations

import json
from typing import Any

from core.job_service import create_upload_job


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    params = (event.get("Details") or {}).get("Parameters") or {}
    filename = (params.get("filename") or params.get("FileName") or "document.pdf").strip()
    case_id = params.get("caseId") or params.get("CaseId")
    correlation = case_id or None

    created = create_upload_job(
        filename=filename,
        actor="connect",
        correlation_id=correlation,
    )

    payload = {
        "jobId": created["jobId"],
        "s3Key": created["s3Key"],
        "correlationId": created["item"].get("correlationId"),
        "message": "Upload document to s3Key via secured channel; pipeline starts on ObjectCreated.",
    }
    return {"statusCode": 200, "body": json.dumps(payload)}
 