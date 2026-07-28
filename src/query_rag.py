"""AppSync resolver that retrieves grounded answers from Amazon Bedrock Knowledge Bases."""

from __future__ import annotations

import os

import boto3

bedrock_runtime = boto3.client("bedrock-agent-runtime")


def handler(event, _context):
    question = event["arguments"]["question"].strip()
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID", "")
    model_arn = os.environ.get("GENERATION_MODEL_ARN", "")
    if not knowledge_base_id or not model_arn:
        return {
            "answer": "RAG is not configured. Set KnowledgeBaseId and GenerationModelArn during deployment.",
            "sessionId": None,
            "citations": [],
        }

    request = {
        "input": {"text": question},
        "retrieveAndGenerateConfiguration": {
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": knowledge_base_id,
                "modelArn": model_arn,
            },
        },
    }
    session_id = event["arguments"].get("sessionId")
    if session_id:
        request["sessionId"] = session_id
    response = bedrock_runtime.retrieve_and_generate(**request)
    citations = []
    for citation in response.get("citations", []):
        for reference in citation.get("retrievedReferences", []):
            location = reference.get("location", {}).get("s3Location", {}).get("uri")
            if location:
                citations.append(location)
    return {
        "answer": response["output"]["text"],
        "sessionId": response.get("sessionId"),
        "citations": sorted(set(citations)),
    }

