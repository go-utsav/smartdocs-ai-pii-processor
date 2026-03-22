from __future__ import annotations

import os
import time
import uuid
from typing import Any

import boto3

from core.models import JobStatus, job_key, sanitize_filename

def _table_name() -> str:
    return os.environ["JOBS_TABLE"]


def _bucket_name() -> str:
    return os.environ["DOCUMENTS_BUCKET"]


def _upload_prefix() -> str:
    return os.environ.get("UPLOAD_PREFIX", "uploads/")


def _results_prefix() -> str:
    return os.environ.get("RESULTS_PREFIX", "results/")


def documents_bucket() -> str:
    return _bucket_name()


def results_prefix() -> str:
    return _results_prefix()


def _ddb():
    return boto3.resource("dynamodb")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def create_upload_job(
    *,
    filename: str,
    actor: str = "api",
    correlation_id: str | None = None,
) -> dict[str, Any]:
    job_id = str(uuid.uuid4())
    safe = sanitize_filename(filename)
    s3_key = f"{_upload_prefix()}{job_id}/{safe}"
    correlation_id = correlation_id or job_id
    item = {
        "jobId": job_id,
        "status": JobStatus.AWAITING_UPLOAD.value,
        "createdAt": _now(),
        "updatedAt": _now(),
        "sourceKey": s3_key,
        "originalFilename": safe,
        "actor": actor,
        "correlationId": correlation_id,
        "errors": [],
    }
    _ddb().Table(_table_name()).put_item(Item=item)
    return {"jobId": job_id, "s3Key": s3_key, "item": item}


def get_job(job_id: str) -> dict[str, Any] | None:
    res = _ddb().Table(_table_name()).get_item(Key=job_key(job_id))
    return res.get("Item")


def update_job(job_id: str, updates: dict[str, Any]) -> None:
    names: dict[str, str] = {}
    values: dict[str, Any] = {}
    expr = []
    for i, (k, v) in enumerate(updates.items()):
        nk = f"#k{i}"
        vk = f":v{i}"
        names[nk] = k
        values[vk] = v
        expr.append(f"{nk} = {vk}")
    names["#u"] = "updatedAt"
    values[":u"] = _now()
    expr.append("#u = :u")
    _ddb().Table(_table_name()).update_item(
        Key=job_key(job_id),
        UpdateExpression="SET " + ", ".join(expr),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )


def list_jobs_recent(*, limit: int = 25) -> list[dict[str, Any]]:
    # Scan is acceptable for portfolio demo volumes; production would use GSI on createdAt.
    res = _ddb().Table(_table_name()).scan(Limit=limit)
    items = res.get("Items", [])
    items.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
    return items[:limit]
