import os

import boto3
import pytest
from moto import mock_aws


@pytest.fixture
def aws_env():
    os.environ["JOBS_TABLE"] = "test-jobs"
    os.environ["DOCUMENTS_BUCKET"] = "test-bucket"
    os.environ["UPLOAD_PREFIX"] = "uploads/"
    os.environ["RESULTS_PREFIX"] = "results/"
    os.environ["KMS_KEY_ARN"] = ""
    os.environ["API_KEY"] = ""
    os.environ["CORS_ORIGIN"] = "*"
    os.environ["PRESIGN_TTL_SECONDS"] = "900"
    os.environ["TEXTRACT_SNS_TOPIC_ARN"] = "arn:aws:sns:eu-west-2:123456789012:test"
    os.environ["TEXTRACT_SERVICE_ROLE_ARN"] = "arn:aws:iam::123456789012:role/textract"
    os.environ["COMPREHEND_LANG"] = "en"
    yield
    for k in (
        "JOBS_TABLE",
        "DOCUMENTS_BUCKET",
        "UPLOAD_PREFIX",
        "RESULTS_PREFIX",
        "KMS_KEY_ARN",
        "API_KEY",
        "CORS_ORIGIN",
        "PRESIGN_TTL_SECONDS",
        "TEXTRACT_SNS_TOPIC_ARN",
        "TEXTRACT_SERVICE_ROLE_ARN",
        "COMPREHEND_LANG",
    ):
        os.environ.pop(k, None)


@pytest.fixture
def mocked_aws(aws_env):
    with mock_aws():
        region = "eu-west-2"
        ddb = boto3.client("dynamodb", region_name=region)
        ddb.create_table(
            TableName=os.environ["JOBS_TABLE"],
            KeySchema=[{"AttributeName": "jobId", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "jobId", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        s3 = boto3.client("s3", region_name=region)
        s3.create_bucket(
            Bucket=os.environ["DOCUMENTS_BUCKET"],
            CreateBucketConfiguration={"LocationConstraint": region},
        )
        yield
