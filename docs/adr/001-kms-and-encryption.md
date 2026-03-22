# ADR 001: KMS and encryption

## Status

Accepted

## Context

The job description emphasises **data protection** and alignment with **DPIA-style** thinking. S3 objects may contain personal data; DynamoDB holds **metadata and PII summaries**, not raw document bodies.

## Decision

- Use a **customer-managed KMS key** (`AWS::KMS::Key`) for:
  - S3 default bucket encryption (`aws:kms`, bucket key enabled).
  - DynamoDB table SSE (`SSEType: KMS`).
- Allow the **account root** full key policy control so IAM roles on Lambdas can be granted `kms:Encrypt` / `kms:Decrypt` without circular CloudFormation dependencies on role ARNs in the key policy.
- Allow **S3 service** use of the key via `kms:ViaService` condition.

## Consequences

- Simpler stack creation (no hard-coded Lambda role ARNs in KMS policy).
- Operators must still ensure **IAM policies** on each Lambda are least-privilege for that CMK.
- Presigned `PUT` URLs include SSE parameters consistent with the CMK when `KMS_KEY_ARN` is set in the environment.
