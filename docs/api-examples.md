# GraphQL usage

Authenticate through Cognito first, then send the ID token to the AppSync endpoint as the `Authorization` header.

```graphql
query Ask {
  ask(question: "What is the project retention policy?") {
    answer
    sessionId
    citations
  }
}
```

Jobs are written to DynamoDB by the upload-triggered workflow. The starter API intentionally wires only the RAG query; add DynamoDB-backed `getJob` and `listJobs` resolvers when a client UI needs job monitoring.
