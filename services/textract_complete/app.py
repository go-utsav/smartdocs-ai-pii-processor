"""SNS (Textract completion) -> Comprehend PII -> DynamoDB + S3 audit artifact."""

from __future__ import annotations

import json
import os
from typing import Any

import boto3

from core.job_service import documents_bucket, get_job, results_prefix, update_job
from core.models import JobStatus, pii_summary_from_entities
from core.pii import entities_for_audit, redact_text
from core.textract import blocks_to_text

COMPREHEND_LANG = os.environ.get("COMPREHEND_LANG", "en")


def _textract():
    return boto3.client("textract")


def _comprehend():
    return boto3.client("comprehend")


def _s3():
    return boto3.client("s3")


def _all_blocks(job_id_textract: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    token: str | None = None
    while True:
        kwargs: dict[str, Any] = {"JobId": job_id_textract}
        if token:
            kwargs["NextToken"] = token
        resp = _textract().get_document_text_detection(**kwargs)
        blocks.extend(resp.get("Blocks", []))
        token = resp.get("NextToken")
        if not token:
            break
    return blocks


def handler(event: dict[str, Any], context: Any) -> None:
    for record in event.get("Records", []):
        raw = record.get("Sns", {}).get("Message", "{}")
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError:
            continue
        api = msg.get("API")
        if api and api != "StartDocumentTextDetection":
            continue
        status = msg.get("Status")
        textract_job_id = msg.get("JobId")
        job_id = msg.get("JobTag") or ""
        if not textract_job_id or not job_id:
            continue

        job = get_job(job_id)
        if not job:
            continue

        if status != "SUCCEEDED":
            update_job(
                job_id,
                {
                    "status": JobStatus.FAILED.value,
                    "errors": (job.get("errors") or []) + [{"textract": msg}],
                },
            )
            continue

        update_job(job_id, {"status": JobStatus.PII_ANALYSIS.value})

        try:
            blocks = _all_blocks(textract_job_id)
            text = blocks_to_text(blocks)
            entities: list[dict[str, Any]] = []
            if text.strip():
                pii_resp = _comprehend().detect_pii_entities(
                    Text=text[:100000],
                    LanguageCode=COMPREHEND_LANG,
                )
                entities = pii_resp.get("Entities", []) or []

            summary = pii_summary_from_entities(entities)
            safe_entities = entities_for_audit(entities)
            redacted = redact_text(text, entities)

            result_doc = {
                "jobId": job_id,
                "textractJobId": textract_job_id,
                "characterCount": len(text),
                "piiSummary": summary,
                "piiEntities": safe_entities,
                "redactedTextPreview": redacted[:2000],
            }
            out_key = f"{results_prefix()}{job_id}.json"
            _s3().put_object(
                Bucket=documents_bucket(),
                Key=out_key,
                Body=json.dumps(result_doc, default=str).encode(),
                ServerSideEncryption="aws:kms",
            )

            update_job(
                job_id,
                {
                    "status": JobStatus.COMPLETE.value,
                    "piiSummary": summary,
                    "resultKey": out_key,
                },
            )
        except Exception as exc:  # noqa: BLE001
            update_job(
                job_id,
                {
                    "status": JobStatus.FAILED.value,
                    "errors": (job.get("errors") or []) + [{"stage": "pii", "message": str(exc)}],
                },
            )
