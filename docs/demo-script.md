# Five-minute demo script

1. Open the locally served browser app at `http://localhost:8080` and select **Sign in**.
2. Create a Cognito user through the hosted UI, then sign in.
3. Upload a text-based PDF or `.txt` document. The browser obtains a short-lived signed S3 URL; it never receives AWS credentials.
4. In Step Functions, show the execution progressing through text extraction and Bedrock synchronization. Refresh the jobs panel to show the record changing state.
5. In the Bedrock console, wait until the ingestion job succeeds.
6. Ask a question whose answer appears in the document. Show the answer and its S3 citations.

## What to say in an interview

“The system stays at zero compute capacity when inactive. An S3 object-created event is routed through EventBridge to a Lambda starter, which creates a Step Functions execution. The workflow normalizes the document, stores only processed text in the RAG source bucket, and starts an incremental Bedrock Knowledge Base ingestion job. Cognito authenticates the client; AppSync scopes uploads and job visibility to the caller; Bedrock Retrieval-and-Generate produces grounded answers with citations.”
