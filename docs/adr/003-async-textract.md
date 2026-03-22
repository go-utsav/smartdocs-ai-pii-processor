# ADR 003: Asynchronous Textract

## Status

Accepted

## Context

`DetectDocumentText` synchronous APIs are limited by Lambda timeout and document size. Production-style **intelligent document processing** typically uses **async** jobs with **SNS** completion.

## Decision

- Use `StartDocumentTextDetection` + **SNS notification channel** + `GetDocumentTextDetection` pagination in the completion Lambda.
- Pass `JobTag` = `jobId` to correlate Textract jobs with DynamoDB rows.

## Consequences

- Higher complexity than synchronous demos, but closer to the **FCA AWS Developer** role (scalable, traceable pipeline).
- End-to-end latency is seconds to minutes depending on document size; the web UI **polls** job status.
