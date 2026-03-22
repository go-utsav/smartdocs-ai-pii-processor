# ADR 002: Logging and PII boundaries

## Status

Accepted

## Context

CloudWatch Logs are widely accessible within an account and retain data by default. Raw document text must not become an unintended **secondary store** of PII.

## Decision

- Lambdas log **job identifiers**, **state transitions**, and **error messages**, not extracted full text.
- Structured PII findings in the **results S3 object** store **entity types, scores, and offsets** (see `core.pii.entities_for_audit`); raw `Text` fields from Comprehend are not persisted to S3/DDB in the default path.
- Redacted previews are truncated (`redactedTextPreview` max 2000 chars) for UI/debug only.

## Consequences

- Forensics rely on **S3 result objects** and **DynamoDB metadata**, not log search, for structured review.
- If deeper debugging is required temporarily, use **narrow, time-bound** log tuning in a non-prod account only.
