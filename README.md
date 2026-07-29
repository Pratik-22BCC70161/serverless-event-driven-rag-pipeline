# Serverless Event-Driven GenAI Processing and RAG Pipeline

I built this project to understand how document processing and RAG (Retrieval-Augmented Generation) can be implemented using serverless AWS services. I also added a local version so the project can be tried without an AWS account or paid API.

The local version is the easiest way to run the project right now. It lets you upload a PDF or text file and ask questions about it using Ollama on your own computer.

## What this project does

```text
Upload a document
        ↓
Extract text and split it into chunks
        ↓
Create embeddings for the chunks
        ↓
Find the most relevant chunks for a question
        ↓
Generate an answer with the local model
```

The AWS design follows the same flow, but uses S3, EventBridge, Lambda, Step Functions, DynamoDB, Bedrock Knowledge Bases, AppSync, and Cognito.

## Features

- Upload `.pdf` and `.txt` files
- Extract text from text-based PDFs
- Split documents into overlapping chunks
- Create local embeddings with Ollama
- Search the most relevant document chunks
- Generate answers with source names
- Store uploads and the local vector index on the same machine
- Includes an AWS SAM template for a serverless deployment later

## Run locally for free

### 1. Install Ollama

Download and install [Ollama for Windows](https://ollama.com/download/windows).

Open a new PowerShell window and download these models:

```powershell
ollama pull embeddinggemma
ollama pull gemma3:4b
```

`embeddinggemma` is used to search the document. `gemma3:4b` is used to write the final answer.

### 2. Set up Python

From the project folder, create a virtual environment and install the required package:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r .\src\requirements.txt
```

### 3. Start the app

```powershell
python .\local_app.py
```

Then open this in your browser:

```text
http://localhost:8080
```

Upload a document, wait for the status to become `COMPLETED`, and ask a question.

## Example questions

- `Summarize this document in simple points.`
- `What are the important deadlines mentioned in the file?`
- `What does the document say about leave policy?`
- `List the main technologies discussed in the document.`

## Project structure

```text
local_app.py        Local RAG backend and HTTP server
local_web/          Simple browser UI for the local version
src/                AWS Lambda functions
template.yaml       AWS SAM infrastructure template
statemachine.asl.json  Step Functions workflow
web/                Browser UI for the AWS version
tests/              Unit tests
docs/               Architecture and demo notes
```

## AWS version (optional)

The repository also contains an AWS serverless version of this project.

```text
S3 upload
  → EventBridge
  → Lambda
  → Step Functions
  → Text extraction Lambda
  → Processed S3 bucket
  → Bedrock Knowledge Base sync
  → AppSync GraphQL API
```

To deploy it, I would need an AWS account, AWS CLI credentials, Amazon Bedrock model access, and a configured Bedrock Knowledge Base. I have not claimed the AWS stack as deployed because it has not been deployed to my own AWS account yet.

## Things I learned while building this

- How RAG works with chunking, embeddings, retrieval, and generation
- Why embeddings are useful for semantic document search
- How local models can be used without sending documents to a third-party API
- How an event-driven AWS architecture can process documents without running servers all the time
- Basics of Lambda, Step Functions, S3 events, GraphQL APIs, and Cognito authentication

## Current limitations

- Scanned PDFs need OCR support such as Amazon Textract or Tesseract
- Local indexing is designed for learning and small document collections
- The local app runs on one computer and is not meant for multiple users
- The AWS version needs deployment and Bedrock configuration before it can be used

## Resume description

> Built a local document question-answering application using Python, Ollama, PDF text extraction, embeddings, and semantic search. Also designed a serverless AWS architecture using Lambda, Step Functions, S3, Bedrock Knowledge Bases, AppSync, DynamoDB, and Cognito for future cloud deployment.

## Important

Do not commit API keys, AWS credentials, or personal documents. The `local_data` folder is ignored by Git because it contains local uploads and embeddings.
