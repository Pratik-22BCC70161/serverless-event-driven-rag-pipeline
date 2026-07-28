# Architecture

```mermaid
flowchart LR
  U[Authenticated client] -->|GraphQL| A[AppSync]
  A --> Q[RAG query Lambda]
  Q --> B[Bedrock Knowledge Base]
  C[Document upload] --> S[Source S3]
  S --> J[Starter Lambda]
  J --> F[Step Functions]
  F --> E[Extract text Lambda]
  E --> P[Processed S3]
  F --> I[Ingestion Lambda]
  I --> B
  F --> D[(DynamoDB job status)]
```

The ingestion path is event-driven: uploads do not require a running server, and Lambda and Step Functions bill only while work is executing. The processed bucket is the S3 source attached to the Bedrock Knowledge Base. Each ingestion run is incremental, so Bedrock only syncs detected changes.

## Security controls

- Cognito authenticates AppSync users.
- S3 buckets block public access and use server-side encryption.
- DynamoDB uses on-demand capacity, point-in-time recovery, and encryption.
- IAM permissions are scoped to the functions that need them. For production, replace the broad Bedrock resource scope with the deployed Knowledge Base ARN.
