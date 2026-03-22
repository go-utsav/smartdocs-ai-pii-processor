"""Amazon Lex V2 fulfillment — creates the same job + presigned upload as HTTP POST /jobs."""

from __future__ import annotations

import os
from typing import Any

import boto3

from core.job_service import create_upload_job, documents_bucket


def _s3():
    return boto3.client("s3")


def _slot_filename(event: dict[str, Any]) -> str:
    try:
        slots = event.get("sessionState", {}).get("intent", {}).get("slots") or {}
        slot = slots.get("filename") or slots.get("FileName")
        if not slot:
            return "document.pdf"
        v = slot.get("value") or {}
        return (
            v.get("interpretedValue")
            or v.get("originalValue")
            or (v.get("resolvedValues") or ["document.pdf"])[0]
        )
    except (TypeError, KeyError, IndexError):
        return "document.pdf"


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    filename = _slot_filename(event)
    created = create_upload_job(filename=filename, actor="lex", correlation_id=None)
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

    intent_name = event.get("sessionState", {}).get("intent", {}).get("name", "CreateDocumentJob")
    msg = (
        f"Created job {job_id}. PUT your file to the presigned URL within "
        f"{os.environ.get('PRESIGN_TTL_SECONDS', '900')} seconds. "
        f"Track status in the web UI or GET /jobs/{{id}}."
    )

    return {
        "sessionState": {
            "dialogAction": {"type": "CloseFulfillment"},
            "intent": {"name": intent_name, "state": "Fulfilled"},
        },
        "messages": [
            {"contentType": "PlainText", "content": msg},
            {"contentType": "PlainText", "content": f"uploadUrl={url}"},
        ],
    }
