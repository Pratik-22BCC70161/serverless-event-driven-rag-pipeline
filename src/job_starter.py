"""Starts one Step Functions execution for each uploaded source document."""

from __future__ import annotations

import json
import os
from urllib.parse import unquote_plus

import boto3

from common import jobs_table, new_job_id, now_epoch

stepfunctions = boto3.client("stepfunctions")


def handler(event, _context):
    started = []
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])
        if key.startswith("uploads/") is False:
            continue

        job_id = new_job_id()
        created_at = now_epoch()
        jobs_table().put_item(
            Item={
                "jobId": job_id,
                "sourceBucket": bucket,
                "sourceKey": key,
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

