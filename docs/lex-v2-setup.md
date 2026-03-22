# Amazon Lex V2 setup (fulfillment)

## Lambda

After deploy, copy output **`LexFulfillmentArn`**.

## Bot (console outline)

1. Create a **Lex V2** bot (English).
2. Add intent **`CreateDocumentJob`**.
3. Add slot **`filename`** (AMAZON.FreeFormInput or AlphaNumeric).
4. Set fulfillment **AWS Lambda** → paste `LexFulfillmentArn`.
5. Grant Lex permission to invoke the function (console adds resource-based policy).

## Behaviour

The fulfillment handler calls the same `create_upload_job` logic as the HTTP API and returns **PlainText** messages including a **presigned PUT URL** (second message). For production you would split “agent-visible” vs “system” channels; this demo keeps both in bot messages for simplicity.
