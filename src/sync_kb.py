"""Runs an incremental Bedrock Knowledge Base ingestion job after a document is processed."""

from __future__ import annotations

import os

import boto3

from common import jobs_table, now_epoch

bedrock_agent = boto3.client("bedrock-agent")


def handler(event, _context):
    job_id = event["jobId"]
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID", "")
    data_source_id = os.environ.get("DATA_SOURCE_ID", "")
    if not knowledge_base_id or not data_source_id:
        return {"syncStatus": "SKIPPED", "reason": "Bedrock IDs have not been configured"}

    jobs_table().update_item(
        Key={"jobId": job_id},
        UpdateExpression="SET #status = :status, updatedAt = :updated",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={":status": "SYNCING", ":updated": now_epoch()},
    )
    result = bedrock_agent.start_ingestion_job(
        knowledgeBaseId=knowledge_base_id, dataSourceId=data_source_id
    )
    return {
        "syncStatus": result["ingestionJob"]["status"],
        "ingestionJobId": result["ingestionJob"]["ingestionJobId"],
    }

