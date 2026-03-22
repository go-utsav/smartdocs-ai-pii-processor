# FCA-style intelligent document processing and PII detection (AWS)

Portfolio project: **async Textract**, **Comprehend PII**, **S3 + SQS + SNS + DynamoDB**, **HTTP API**, optional **Lex** and **Connect** hooks, **pytest + moto**, and **GitHub Actions** CI/CD with **OIDC** to AWS.

## Five-minute demo script

1. **Deploy** the stack (see below). Note **HttpApiUrl** and **DocumentsBucketName** from stack outputs.
2. Open the **web UI**: `cd web && cp .env.example .env` — set `VITE_API_URL` to `HttpApiUrl` (no trailing slash). Run `npm install && npm run dev`.
3. Choose a small **PDF or image**, click **Upload & process**. Watch the job move `AWAITING_UPLOAD` → `EXTRACTING` → `PII_ANALYSIS` → `COMPLETE`.
4. Show **DynamoDB** item fields (`correlationId`, `piiSummary`, `resultKey`) and the **S3** object at `results/{jobId}.json`.
5. Mention **SQS DLQ** on ingest, **KMS** at rest, and **CI** running `pytest` + `sam validate` on every PR.

## Architecture

See [docs/architecture.md](docs/architecture.md) and ADRs under [docs/adr/](docs/adr/).

## Prerequisites

- **AWS CLI** configured (`aws sts get-caller-identity`).
- **SAM CLI** (`pip install aws-sam-cli` or [official install](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)).
- **Python 3.11+**, **Node 20+** (for the web UI).

## Deploy (first time)

From the repository root:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
sam build -t infra/template.yaml
sam deploy -t infra/template.yaml --guided
```

Use capabilities **CAPABILITY_IAM**. After deploy, set `web/.env` `VITE_API_URL` to the **HttpApi** output.

### Optional API key

Pass stack parameter `ApiKey` (non-empty). The UI can send header `x-api-key`; Lambdas enforce it when set.

## Local development

```bash
make install
make test
make web-build
```

## AWS CLI snippets

```bash
# Tail ingest logs
aws logs tail /aws/lambda/<stack>-IngestFunction-XXXX --follow

# Inspect DynamoDB job
aws dynamodb get-item --table-name <JobsTableName> --key '{"jobId":{"S":"<id>"}}'

# Re-drive one SQS message (if you know the body) — prefer console DLQ inspection for learning
aws sqs receive-message --queue-url <IngestQueueUrl> --max-number-of-messages 1
```

## CI/CD from GitHub to AWS (OIDC)

1. In **IAM**, create an **OIDC identity provider** for `https://token.actions.githubusercontent.com` (audience `sts.amazonaws.com`).
2. Create a **role** trusted by that provider, conditioned on your repo (and branch), with permissions to deploy the stack (CloudFormation, S3 artifact buckets, Lambda, IAM for stack roles, etc.).
3. In GitHub: repository secret **`AWS_ROLE_TO_ASSUME`** = role ARN; variable **`AWS_REGION`**; variable **`STACK_NAME`** (e.g. `fca-docs-processor-dev`).
4. Create environment **`dev`** if you use protection rules; the workflow [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) targets it.

Pull requests run [`.github/workflows/ci.yml`](.github/workflows/ci.yml) (tests, web build, `sam validate`).

## Job description mapping

See [docs/jd-mapping-jr0020992.md](docs/jd-mapping-jr0020992.md).

## Lex and Connect

- **Lex V2**: [docs/lex-v2-setup.md](docs/lex-v2-setup.md)
- **Connect**: [docs/connect-amazon-connect.md](docs/connect-amazon-connect.md)

## Repository layout

| Path | Purpose |
| --- | --- |
| [infra/template.yaml](infra/template.yaml) | SAM infrastructure and Lambdas |
| [packages/core/](packages/core/core/) | Shared Python domain logic |
| [services/](services/) | Lambda handler packages |
| [web/](web/) | Vite + React demo UI |
| [tests/](tests/) | pytest + moto |
| [docs/](docs/) | Architecture, ADRs, JD mapping |

## Licence

MIT — adjust as needed for your portfolio.
