"""GET /jobs"""

from __future__ import annotations

import json
import os
from typing import Any

from core.job_service import list_jobs_recent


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
    items = list_jobs_recent(limit=50)
    return _resp(200, {"jobs": items})
