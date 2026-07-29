"""Starts one Step Functions execution for each uploaded source document."""

from __future__ import annotations

import json
import os
from urllib.parse import unquote_plus

import boto3

from common import jobs_table, new_job_id, now_epoch

stepfunctions = None


def handler(event, _context):
    global stepfunctions
    if stepfunctions is None:
        stepfunctions = boto3.client("stepfunctions")
    started = []
    if "Records" in event:  # Kept for direct S3-event invocation in local tests.
        records = (
            (record["s3"]["bucket"]["name"], record["s3"]["object"]["key"])
            for record in event["Records"]
        )
    elif event.get("source") == "aws.s3":  # Amazon EventBridge S3 event.
        detail = event["detail"]
        records = [(detail["bucket"]["name"], detail["object"]["key"])]
    else:
        raise ValueError("Expected an S3 or EventBridge S3 object-created event")

    for bucket, raw_key in records:
        key = unquote_plus(raw_key)
        if key.startswith("uploads/") is False:
            continue

        job_id = new_job_id()
        created_at = now_epoch()
        key_parts = key.split("/", 2)
        owner_sub = key_parts[1] if len(key_parts) == 3 else None
        jobs_table().put_item(
            Item={
                "jobId": job_id,
                "sourceBucket": bucket,
                "sourceKey": key,
                "ownerSub": owner_sub,
                "status": "QUEUED",
                "createdAt": created_at,
                "updatedAt": created_at,
            }
        )
        payload = {"jobId": job_id, "sourceBucket": bucket, "sourceKey": key}
        stepfunctions.start_execution(
            stateMachineArn=os.environ["STATE_MACHINE_ARN"],
            name=job_id,
            input=json.dumps(payload),
        )
        started.append(job_id)
    return {"jobIds": started}
