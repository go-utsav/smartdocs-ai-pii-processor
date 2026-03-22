# Mapping: FCA job JR0020992 (AWS Developer) ↔ this repo

This is a **portfolio mapping** for interview conversation — not an official FCA artefact.

## Minimum skills (from advert)

| Requirement | Where it shows up |
| --- | --- |
| Lambda develop / deploy / debug | Multiple functions in [`infra/template.yaml`](../infra/template.yaml); Python handlers under [`services/`](../services/); X-Ray tracing enabled globally. |
| Amazon Connect | [`docs/connect-amazon-connect.md`](connect-amazon-connect.md) + [`services/connect_invokable/`](../services/connect_invokable/) + [`tests/fixtures/connect_sample_event.json`](../tests/fixtures/connect_sample_event.json). |
| DynamoDB | `JobsTable` + job lifecycle fields. |
| S3, SNS, SQS | Ingest queue + DLQ, Textract SNS topic, document buckets/prefixes. |
| Textract, Comprehend | Async detection + `DetectPiiEntities` in [`services/textract_complete/app.py`](../services/textract_complete/app.py). |
| Lex | [`services/lex_fulfillment/app.py`](../services/lex_fulfillment/app.py) — wire bot in console to published Lambda ARN (output). |

## Essential skills

| Requirement | Where it shows up |
| --- | --- |
| AWS AI services, scalable pattern | Async Textract + Comprehend; SQS buffer; idempotent ingest. |
| APIs / CLI / SDKs | boto3 in Lambdas; CLI examples in root [`README.md`](../README.md). |
| CI/CD on AWS | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) + [`deploy.yml`](../.github/workflows/deploy.yml) (OIDC). |
| Python | All Lambdas + [`packages/core/`](../packages/core/core/). |
| TDD / DevOps | [`tests/`](../tests/) with **pytest** + **moto**; branch protection recommended (documented in README). |

## Not implemented (explicit extension points)

- **Salesforce** integration: add an adapter that calls `POST /jobs` or writes directly to S3 with the same key convention; keep IAM boundaries.
- **Amazon Macie** / org-wide data discovery: out of scope for this repo; mention as complementary control in governance discussion.
