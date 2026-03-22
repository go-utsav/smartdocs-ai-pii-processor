---
name: FCA AWS showcase project
overview: Build a deployable, Python-based serverless document pipeline (S3 → Textract → Comprehend PII → DynamoDB audit + SNS/SQS) with a small web UI for uploads and job status, plus CI/CD, TDD, and architecture docs that explicitly map to the JR0020992 skill list—including lightweight Lex and “Connect-invokable” Lambda shapes without provisioning full Connect.
todos:
  - id: scaffold-repo
    content: "Create monorepo layout: SAM template (S3/KMS/DDB/SNS/SQS/API GW/Lambdas), Python packaging, shared core lib, pytest + moto baseline."
    status: completed
  - id: pipeline-workers
    content: Implement S3→SQS→StartTextract, SNS completion→extract text→Comprehend Detect PII→write DynamoDB + results S3 object; DLQs and idempotency keys.
    status: completed
  - id: api-ui
    content: "HTTP API: presigned upload + job GET; minimal Vite/React UI with upload + polling + results/audit view."
    status: completed
  - id: lex-connect-touch
    content: Add Lex V2 fulfillment Lambda reusing core enqueue path; document Connect-invokable contract + fixture test.
    status: completed
  - id: cicd-docs
    content: GitHub Actions (OIDC) deploy to dev; docs/architecture.md + ADRs + JD skill mapping page; README demo script.
    status: completed
isProject: false
---

# FCA AWS Developer portfolio: intelligent document + PII pipeline

## Goal

A **public GitHub repo** you can link from your application/CV, with a **minimal hosted UI** (upload a sample PDF/image, watch processing status, view detected PII categories and an **audit-oriented** result record). The implementation should read like a **regulated-data-aware** prototype: encryption, least privilege, structured audit fields, and clear extension points for governance/security review.

## Skill-to-artifact map (what reviewers should see)

- **Lambda (develop/deploy/debug)**: Multiple single-purpose functions behind API Gateway and S3/SNS events; structured logging (correlation `jobId`), X-Ray optional later.
- **Textract + Comprehend + S3 + SNS**: Async Textract job with **SNS completion notification**; extracted text → **Comprehend Detect PII**; inputs/outputs in **S3** with KMS; **SNS** topic for Textract completion (and optionally a separate “processing complete” topic for demos).
- **SQS**: **Standard queue** as an integration buffer (e.g. S3 event → SQS → Lambda) **and** DLQs on all Lambdas—shows decoupling + operational safety called out in the JD.
- **DynamoDB**: Job state machine + **audit attributes** (`createdAt`, `updatedAt`, `textractJobId`, `sha256`, `sourceKey`, `actor`, `correlationId`, `piiSummary`, `errors`).
- **APIs / CLI / SDKs**: App code uses **boto3**; README includes **AWS CLI** recipes (deploy, tail logs, replay message); optional thin **Makefile** wrapping common CLI.
- **CI/CD**: **GitHub Actions** → `sam build && sam deploy` (or `cdk deploy`) to a **dev** stack on tag/main; includes **pytest** gate.
- **Python proficiency**: Shared library package for parsing Textract blocks + Comprehend response normalization.
- **TDD**: `pytest` + `**moto`** (and/or `botocore.stub.Stubber`) for unit tests on handlers and domain logic; contract tests for S3 event payload shape.
- **DevOps / promotions**: Documented **environments** (`dev`/`staging` naming), parameter files, and a **manual approval** gate pattern for prod (even if you only deploy dev for the portfolio).
- **Architecture governance narrative**: `docs/architecture.md` + **C4-style** diagram (Mermaid) + **ADR** folder (KMS, retention, PII handling boundaries, why async Textract).
- **DPIA / data protection alignment (documentation, not legal advice)**: Explicit **data flow**, **encryption at rest** (S3 + DynamoDB + SNS/SQS where applicable), **IAM boundaries**, **no long-term storage of raw PII in logs**, and a **“right to erasure / retention”** section as configurable TTL/delete patterns.
- **Amazon Lex + Amazon Connect (JD minimum list)** without over-scoping:
  - **Lex (V2)**: A small bot + Lambda fulfillment that **enqueues the same `jobId` pipeline** (or calls the same service module)—proves “orchestration entry point” competency.
  - **Connect**: Provide a **documented Lambda contract** (sample event JSON) showing how a Contact Flow could invoke the same processing Lambda for “document submitted to case” workflows—**no need** to provision a phone system for the portfolio.

**Not provable in code (surface explicitly in README):** graduate degree, AWS certifications (add badges/links), Salesforce integration (describe as future adapter behind an interface).

## Proposed runtime architecture

```mermaid
flowchart LR
  UI[WebUI] --> APIGW[ApiGateway]
  APIGW --> L1[Lambda_PresignAndCreateJob]
  L1 --> DDB[DynamoDB_Jobs]
  L1 --> S3in[S3_Uploads]
  UI --> S3in
  S3in --> SQS1[SQS_Ingest]
  SQS1 --> L2[Lambda_StartTextract]
  L2 --> Textract[Textract_Async]
  Textract --> SNSt[SNSTextractDone]
  SNSt --> L3[Lambda_TextractComplete]
  L3 --> Comp[Comprehend_DetectPII]
  L3 --> DDB
  L3 --> S3out[S3_Results]
  APIGW --> L4[Lambda_GetJob]
  L4 --> DDB
  Lex[LexV2] --> L5[Lambda_Fulfillment]
  L5 --> L1
```



## Repository layout (concise)

- `[/infra](infra)` — **AWS SAM** (recommended for speed/clarity for Lambda-centric roles) *or* CDK Python; single stack parameters for account/region/KMS key ARN.
- `[/packages/core](packages/core)` — shared Python: Textract block text extraction, PII redaction/summary helpers, job model validation (`pydantic` optional).
- `[/services/api](services/api)` — Lambdas: `presign_upload`, `get_job`, `list_jobs` (minimal).
- `[/services/workers](services/workers)` — Lambdas: `ingest_from_sqs`, `textract_complete_from_sns` (or SNS→SQS subscription for throttling if you want extra polish).
- `[/services/lex](services/lex)` — Lex fulfillment Lambda + exported bot definition JSON (or SAM resource) if feasible.
- `[/web](web)` — Vite + React (or Next static export) hosted on **S3 + CloudFront** *or* served locally against deployed API; uses presigned PUT upload + polling `GET /jobs/{id}`.
- `[/tests](tests)` — unit tests with mocks; a few **golden-file** JSON fixtures for Textract/Comprehend responses.
- `[/docs](docs)` — architecture, threat model lite, ADRs, **“How this maps to FCA JD JR0020992”** page.

## Security and compliance touches (high signal, low theater)

- S3 buckets: **Block Public Access**, SSE-KMS, separate **upload prefix** vs **results prefix**.
- IAM: per-function policies; no `Resource: "*"` except where unavoidable (and comment why).
- Logging: log **identifiers**, not raw document text; optionally hash excerpts.
- UI: Cognito **optional**; for portfolio speed, use **HTTP API JWT authorizer** *or* API key + note hardening path.

## CI/CD (GitHub Actions)

- On PR: `python -m pip install …`, `ruff`/`black` (optional), `pytest`.
- On `main`: `sam build` → `sam deploy --no-confirm-changeset` to **dev** using OIDC (`aws-actions/configure-aws-credentials`).
- Artifact: packaged templates + published **architecture diagram** from `docs/`.

## MVP milestones (execution order)

1. **SAM skeleton** + S3/DDB/SNS/SQS + minimal Lambdas wired with mocked integrations passing tests.
2. **Real Textract async path** in a personal dev account; tune timeouts and IAM.
3. **Comprehend PII** enrichment + DynamoDB record shape stable for UI.
4. **Web UI**: presigned upload, job polling, results view (tables + downloadable JSON).
5. **Lex fulfillment** path calling shared “create job” logic.
6. **Connect contract doc** + sample invocation payload + test asserting handler compatibility.
7. **Polish README**: 5-minute demo script, cost guardrails (S3 lifecycle expire uploads), screenshots.

## What you will personally need ready

- AWS account + admin (or sufficiently broad) access for initial deploy.
- Decide **one** IaC tool: **SAM** (default recommendation here) vs CDK Python—both are credible; SAM is usually faster for reviewers to skim `template.yaml`.

## Deliverable for interviews

- Live **dev** URL (CloudFront) + API base URL, or a **screen recording** if you do not want public endpoints.
- Walkthrough: “S3 upload triggers governed pipeline, Textract completion via SNS, PII via Comprehend, audit row in DynamoDB, DLQ/SQS safety, CI/CD, tests.”

