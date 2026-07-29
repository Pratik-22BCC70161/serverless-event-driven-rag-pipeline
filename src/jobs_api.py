"""Cognito-aware AppSync resolver for viewing only the caller's document jobs."""

from __future__ import annotations

import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["JOBS_TABLE"])


def _authorised_job(job, owner_sub):
    return job if job and job.get("ownerSub") == owner_sub else None


def handler(event, _context):
    owner_sub = event["identity"]["sub"]
    field_name = event["info"]["fieldName"]
    if field_name == "getJob":
        response = table.get_item(Key={"jobId": event["arguments"]["jobId"]})
        return _authorised_job(response.get("Item"), owner_sub)
    if field_name == "listJobs":
        limit = min(int(event["arguments"].get("limit") or 20), 100)
        response = table.scan(
            FilterExpression="ownerSub = :owner_sub",
            ExpressionAttributeValues={":owner_sub": owner_sub},
            Limit=limit,
        )
        return response.get("Items", [])
    raise ValueError(f"Unsupported jobs field: {field_name}")
