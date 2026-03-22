# Amazon Connect integration (contract)

This stack exposes **`ConnectInvokableFunction`** (see CloudFormation output `ConnectInvokableArn`). You can invoke it from a **Contact flow** “Invoke AWS Lambda function” block when a document reference or case id is available.

## Request shape (example)

See [`tests/fixtures/connect_sample_event.json`](../tests/fixtures/connect_sample_event.json).

Minimal parameters expected under `Details.Parameters`:

- `filename` — original file name for the upload key.
- `caseId` (optional) — stored as `correlationId` on the job for audit.

## Response shape

The handler returns:

```json
{
  "statusCode": 200,
  "body": "{\"jobId\":\"...\",\"s3Key\":\"uploads/...\",\"correlationId\":\"...\",\"message\":\"...\"}"
}
```

In Connect, map `$.External.body` (or parse JSON) into contact attributes for downstream flows (e.g. push the `jobId` to CRM, or route to a secure upload IVR).

## Upload path

This Lambda **does not** return a presigned URL (to keep the Connect contract small). Options:

- Use **presigned URLs** from a privileged backend the agent already uses, or
- Use **authenticated portal** upload keyed by `jobId` (same as the React demo).

## IAM

Grant Connect service permission to invoke the Lambda (`lambda:InvokeFunction` on `ConnectInvokableArn`).
