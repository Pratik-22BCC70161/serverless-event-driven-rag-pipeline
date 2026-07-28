"""Extracts text from a source document and saves normalized text for Bedrock ingestion."""

from __future__ import annotations

import os
import re

import boto3
from pypdf import PdfReader

from common import jobs_table, now_epoch

s3 = boto3.client("s3")


def _extract_pdf(local_path: str) -> str:
    reader = PdfReader(local_path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_text(local_path: str, key: str) -> str:
    if key.lower().endswith(".pdf"):
        return _extract_pdf(local_path)
    with open(local_path, "r", encoding="utf-8", errors="replace") as source:
        return source.read()


def _normalise(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()


def handler(event, _context):
    job_id = event["jobId"]
    source_bucket = event["sourceBucket"]
    source_key = event["sourceKey"]
    local_path = f"/tmp/{job_id}-{os.path.basename(source_key)}"
    jobs_table().update_item(
        Key={"jobId": job_id},
        UpdateExpression="SET #status = :status, updatedAt = :updated",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={":status": "EXTRACTING", ":updated": now_epoch()},
    )
    s3.download_file(source_bucket, source_key, local_path)
    text = _normalise(_extract_text(local_path, source_key))
    if not text:
        raise ValueError("No extractable text found. Use text-based PDFs or .txt files.")

    processed_key = f"processed/{job_id}.txt"
    s3.put_object(
        Bucket=os.environ["PROCESSED_BUCKET"],
        Key=processed_key,
        Body=text.encode("utf-8"),
        ContentType="text/plain; charset=utf-8",
        Metadata={"source-key": source_key, "job-id": job_id},
    )
    return {"processedKey": processed_key, "characterCount": len(text)}

