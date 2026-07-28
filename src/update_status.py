"""Updates the document job record at workflow boundaries."""

from __future__ import annotations

from common import jobs_table, now_epoch


def handler(event, _context):
    status = event["status"]
    values = {":status": status, ":updated": now_epoch()}
    expression = "SET #status = :status, updatedAt = :updated"
    if "details" in event:
        expression += ", details = :details"
        values[":details"] = event["details"]
    jobs_table().update_item(
        Key={"jobId": event["jobId"]},
        UpdateExpression=expression,
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues=values,
    )
    return {"jobId": event["jobId"], "status": status}

