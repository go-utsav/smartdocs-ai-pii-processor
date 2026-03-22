"""S3 -> SQS -> start Textract async (DocumentTextDetection)."""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any
from urllib.parse import unquote_plus

import boto3

from core.job_service import get_job, update_job
from core.models import JobStatus

SNS_TOPIC_ARN = os.environ.get("TEXTRACT_SNS_TOPIC_ARN", "")
TEXTRACT_ROLE_ARN = os.environ.get("TEXTRACT_SERVICE_ROLE_ARN", "")


def _textract():
    return boto3.client("textract")


def handler(event: dict[str, Any], context: Any) -> None:
    for record in event.get("Records", []):
        body = record.get("body", "{}")
        try:
            msg = json.loads(body)
        except json.JSONDecodeError:
            continue
        for s3_rec in msg.get("Records", []):
            s3 = s3_rec.get("s3", {})
            bkt = s3.get("bucket", {}).get("name")
            key = unquote_plus(s3.get("object", {}).get("key", ""))
            if not bkt or not key:
                continue
            parts = key.split("/")
            if len(parts) < 3 or parts[0] != "uploads":
                continue
            job_id = parts[1]
            process_object(bkt, key, job_id)


def process_object(bucket: str, key: str, job_id: str) -> None:
    job = get_job(job_id)
    if not job:
        return
    status = job.get("status")
    if status in (
        JobStatus.EXTRACTING.value,
        JobStatus.PII_ANALYSIS.value,
        JobStatus.COMPLETE.value,
    ):
        return
    if job.get("textractJobId"):
        return

    etag = ""
    try:
        head = boto3.client("s3").head_object(Bucket=bucket, Key=key)
        etag = str(head.get("ETag", "")).strip('"')
    except Exception:
        pass
    sha = hashlib.sha256(f"{bucket}/{key}/{etag}".encode()).hexdigest()

    update_job(
        job_id,
        {
            "status": JobStatus.EXTRACTING.value,
            "sha256": sha,
        },
    )

    resp = _textract().start_document_text_detection(
        DocumentLocation={"S3Object": {"Bucket": bucket, "Name": key}},
        NotificationChannel={
            "SNSTopicArn": SNS_TOPIC_ARN,
            "RoleArn": TEXTRACT_ROLE_ARN,
        },
        JobTag=job_id,
    )
    tid = resp.get("JobId")
    if tid:
        update_job(job_id, {"textractJobId": tid})
