# Architecture

## Context (C4 container)

This repository implements a **serverless document pipeline** aligned with FCA Digital Systems themes: **PII-aware processing**, **auditability**, and **AWS-native AI services**.

```mermaid
flowchart LR
  UI[WebUI] --> APIGW[HttpApi]
  APIGW --> L1[Lambda_Presign]
  L1 --> DDB[(DynamoDB_Jobs)]
  L1 --> S3in[S3_Uploads]
  UI --> S3in
  S3in --> SQS[SQS_Ingest]
  SQS --> L2[Lambda_StartTextract]
  L2 --> TX[Textract_Async]
  TX --> SNS[SNS_TextractDone]
  SNS --> L3[Lambda_TextractComplete]
  L3 --> CP[Comprehend_PII]
  L3 --> DDB
  L3 --> S3out[S3_Results]
  APIGW --> L4[Lambda_GetJob]
  L4 --> DDB
  Lex[LexV2] --> L5[Lambda_LexFulfillment]
  L5 --> L1
```

## Data flow

1. **Create job** — `POST /jobs` creates a `jobId`, writes a DynamoDB item (`AWAITING_UPLOAD`), returns a **presigned PUT** to `uploads/{jobId}/{filename}`.
2. **Upload** — Browser (or CLI) `PUT`s the object to S3 (SSE-KMS when deployed).
3. **Ingest** — `s3:ObjectCreated` on prefix `uploads/` sends a message to **SQS**; **Lambda** calls `StartDocumentTextDetection` with **SNS** completion channel.
4. **Complete** — SNS delivers Textract status; Lambda runs `GetDocumentTextDetection`, then **Comprehend `DetectPiiEntities`**, updates DynamoDB (`piiSummary`, `resultKey`, `COMPLETE`), and writes a JSON artifact under `results/{jobId}.json`.

## Audit fields (DynamoDB)

| Field | Purpose |
| --- | --- |
| `jobId` | Primary key / correlation |
| `createdAt`, `updatedAt` | Timestamps (UTC) |
| `actor` | `api`, `lex`, or `connect` |
| `correlationId` | Optional case / contact reference |
| `sha256` | Content fingerprint (bucket/key/etag) |
| `textractJobId` | Async Textract id |
| `piiSummary` | Aggregated entity counts (no raw spans in DDB) |
| `resultKey` | S3 key of structured JSON result |
| `errors` | Structured failure notes |

## Security controls (summary)

- **KMS** CMK for S3 buckets and DynamoDB (see [ADR 001](adr/001-kms-and-encryption.md)).
- **S3** Block Public Access; lifecycle expiry on `uploads/` (see template).
- **Least privilege** IAM per Lambda; **SQS DLQ** on ingest queue.
- **Logging**: Lambdas log ids and states, not full document text (see [ADR 002](adr/002-logging-and-pii.md)).

## Operational notes

- **Region**: deploy in a single region close to you (e.g. `eu-west-2`); set the same in SAM deploy.
- **Cost**: Textract + Comprehend are usage-based; use small PDFs for demos; S3 lifecycle limits stale uploads.
