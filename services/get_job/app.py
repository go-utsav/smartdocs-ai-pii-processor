"""GET /jobs/{jobId}"""

from __future__ import annotations

import json
import os
from typing import Any

from core.job_service import get_job


def _resp(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": os.environ.get("CORS_ORIGIN", "*"),
        },
        "body": json.dumps(body, default=str),
    }


def _check_api_key(headers: dict[str, str]) -> bool:
    expected = os.environ.get("API_KEY", "").strip()
    if not expected:
        return True
    return headers.get("x-api-key", headers.get("X-Api-Key", "")) == expected


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if not _check_api_key(headers):
        return _resp(401, {"error": "Unauthorized"})

    job_id = (
        (event.get("pathParameters") or {}).get("jobId")
        or (event.get("pathParameters") or {}).get("proxy")
        or ""
    ).strip()
    if not job_id:
        return _resp(400, {"error": "Missing jobId"})

    item = get_job(job_id)
    if not item:
        return _resp(404, {"error": "Not found"})
    return _resp(200, {"job": item})
