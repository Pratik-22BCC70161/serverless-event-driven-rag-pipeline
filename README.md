# Serverless Event-Driven GenAI Processing & RAG Pipeline

A portfolio-ready AWS project that ingests documents asynchronously, extracts normalized text, syncs it to an Amazon Bedrock Knowledge Base, and exposes grounded answers through a Cognito-protected AppSync GraphQL API.

## Run it free on your laptop

Use the local mode if you do not want an AWS account or cloud costs. It provides the same document upload → retrieval → grounded-answer experience on your computer using Ollama and a local JSON vector index. Nothing leaves your machine.

1. Install [Ollama for Windows](https://ollama.com/download), then open a new PowerShell window and download the two local models:

   ```powershell
   ollama pull embeddinggemma
   ollama pull gemma3:4b
   ```

2. From this repository, start the local app:

   ```powershell
   .\.tooling\Scripts\python.exe .\local_app.py
   ```

3. Open [http://localhost:8080](http://localhost:8080), upload a text-based PDF or `.txt` file, wait for its status to become `COMPLETED`, then ask questions about it.

The first model download is large and local inference needs sufficient RAM; `gemma3:4b` is a practical starting point. You can change the models without code changes:

```powershell
$env:GENERATION_MODEL = 'gemma3:4b'
$env:EMBEDDING_MODEL = 'embeddinggemma'
.\.tooling\Scripts\python.exe .\local_app.py
```

For a clean local demo, delete the ignored `local_data` folder. It contains your uploaded documents and their locally generated embeddings.

## What it demonstrates

- **Scale-to-zero ingestion:** an S3 upload invokes Lambda, which starts a Step Functions workflow. No servers run while idle.
- **Document processing:** Lambda extracts text from `.txt` and text-based `.pdf` documents and writes a normalized copy to a private processed-data bucket.
- **RAG synchronization:** the workflow calls `StartIngestionJob` for an existing S3-backed Bedrock Knowledge Base data source.
- **Secure browser workflow:** Cognito hosted UI protects AppSync; the included static browser app signs users in, creates short-lived S3 upload URLs, shows only their jobs, and calls `ask` for grounded answers.
- **Cost-aware design:** Lambda, Step Functions Standard, DynamoDB on-demand, and S3 avoid fixed compute capacity. Any percentage saving must be validated against a measured baseline.
- **Free development mode:** a local Ollama implementation demonstrates RAG without AWS credentials, a paid API, or cloud data transfer.

## Architecture

See [the architecture diagram](docs/architecture.md). Uploads go to `uploads/` in the source bucket; the workflow writes `processed/<job-id>.txt` to the processed bucket, which Bedrock ingests.

## Prerequisites

- AWS CLI configured for an account and Region that supports Amazon Bedrock Knowledge Bases.
- AWS SAM CLI and Docker (for `sam build`).
- Python 3.12.
- Model access enabled for the generation model you choose.
- An existing Bedrock Knowledge Base with an **S3 data source pointing at the processed bucket**. This separation makes the base infrastructure deployable without committing to one vector-store option; see [AWS's Knowledge Base CloudFormation reference](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-bedrock-knowledgebase.html).
- A globally unique value for `CognitoDomainPrefix`, such as `serverless-rag-yourname-2026`.

## Deploy

1. Install local dependencies and validate the project:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements-dev.txt
   $env:PYTHONPATH = 'src'
   pytest -q
   sam validate --lint
   sam build --use-container
   ```

2. Run the guided deployment. The first deployment can omit the three Bedrock parameters to validate ingestion and API infrastructure independently.

   ```powershell
   .\.tooling\Scripts\sam.exe deploy --guided
   ```

3. In the Bedrock console (or a separate CloudFormation stack), create a Knowledge Base using the `ProcessedBucketName` output as its S3 source, then redeploy with its IDs and an enabled generation-model ARN:

   ```powershell
   .\.tooling\Scripts\sam.exe deploy --parameter-overrides KnowledgeBaseId=ABCDEFGHIJ DataSourceId=ABCDEFGHIJ GenerationModelArn=arn:aws:bedrock:REGION::foundation-model/MODEL_ID
   ```

4. Configure and run the browser app. Copy the example configuration and fill it using your CloudFormation outputs (`GraphQlUrl`, `UserPoolClientId`, and `CognitoHostedUiBaseUrl`):

   ```powershell
   Copy-Item .\web\config.js.example .\web\config.js
   .\.tooling\Scripts\python.exe -m http.server 8080 --directory .\web
   ```

   Open [http://localhost:8080](http://localhost:8080), sign up/sign in through Cognito, upload a document, and ask a question after its Bedrock sync finishes.

5. Alternatively, upload a supported document from the AWS CLI:

   ```powershell
   aws s3 cp .\sample.pdf s3://YOUR_UPLOAD_BUCKET/uploads/sample.pdf
   ```

6. Watch the workflow in Step Functions and Bedrock sync history. The web app refreshes the caller's DynamoDB job records automatically.

## Local test

```powershell
$env:PYTHONPATH = 'src'
pytest -q
```

## Important implementation notes

- Image-only/scanned PDFs need Amazon Textract or an OCR layer. This version deliberately fails clearly for them instead of silently ingesting an empty document.
- A Bedrock ingestion job is asynchronous. The workflow records that ingestion was started; production dashboards can optionally poll `GetIngestionJob` until completion.
- `createUploadUrl`, `getJob`, and `listJobs` are authenticated GraphQL resolvers. Job records are restricted to the Cognito user who requested the upload URL.
- The browser app is static and runs locally for demonstration. Host the `web/` directory behind CloudFront/S3 or another HTTPS host before using it publicly, then add that URL to `CallbackUrls` and `UploadCorsOrigins`.

## Resume-ready project description

> Developed a serverless, event-driven document-ingestion and RAG pipeline using AWS Lambda and Step Functions. Automated text extraction and incremental synchronization to Amazon Bedrock Knowledge Bases, and built a Cognito-protected AppSync GraphQL interface for grounded AI responses. Used on-demand serverless services (Lambda, Step Functions, DynamoDB, and S3) to eliminate idle compute capacity.

Avoid publishing an unverified percentage such as “65% cost savings.” Add it only if you retain a baseline and a Cost Explorer comparison.

## Repository hygiene

No credentials belong in this repository. Use AWS IAM roles, profiles, Parameter Store, or Secrets Manager. Before making the repository public, enable GitHub secret scanning and review the commit history.
