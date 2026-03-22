"""POST /jobs — create job row and return presigned S3 PUT URL."""

from __future__ import annotations

import json
import os
from typing import Any

import boto3

from core.job_service import create_upload_job, documents_bucket

_CLIENT = None


def _s3():
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = boto3.client("s3")
    return _CLIENT


def _check_api_key(headers: dict[str, str]) -> bool:
    expected = os.environ.get("API_KEY", "").strip()
    if not expected:
        return True
    return headers.get("x-api-key", headers.get("X-Api-Key", "")) == expected


def _resp(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": os.environ.get("CORS_ORIGIN", "*"),
        },
        "body": json.dumps(body, default=str),
    }


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if not _check_api_key(headers):
        return _resp(401, {"error": "Unauthorized"})

    try:
        body_raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            import base64

            body_raw = base64.b64decode(body_raw).decode()
        body = json.loads(body_raw)
    except (json.JSONDecodeError, ValueError):
        return _resp(400, {"error": "Invalid JSON body"})

    filename = (body.get("filename") or "document.pdf").strip()
    correlation_id = body.get("correlationId")

    created = create_upload_job(filename=filename, actor="api", correlation_id=correlation_id)
    job_id = created["jobId"]
    key = created["s3Key"]

    kms_arn = os.environ.get("KMS_KEY_ARN", "").strip()
    put_params: dict[str, Any] = {"Bucket": documents_bucket(), "Key": key}
    if kms_arn:
        put_params["ServerSideEncryption"] = "aws:kms"
        put_params["SSEKMSKeyId"] = kms_arn
    else:
        put_params["ServerSideEncryption"] = "AES256"

    url = _s3().generate_presigned_url(
        ClientMethod="put_object",
        Params=put_params,
        ExpiresIn=int(os.environ.get("PRESIGN_TTL_SECONDS", "900")),
        HttpMethod="PUT",
    )

    return _resp(
        201,
        {
            "jobId": job_id,
            "uploadUrl": url,
            "s3Key": key,
            "correlationId": created["item"].get("correlationId"),
            "instructions": "HTTP PUT the file bytes to uploadUrl with the same headers S3 expects (SSE-KMS is pre-signed).",
        },
    )
