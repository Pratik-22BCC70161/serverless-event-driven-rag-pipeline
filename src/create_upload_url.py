"""Creates an authenticated, short-lived URL for a browser to upload a document."""

from __future__ import annotations

import os
import re
import uuid
from pathlib import PurePath

import boto3

s3 = boto3.client("s3")
SUPPORTED_CONTENT_TYPES = {"application/pdf", "text/plain"}


def handler(event, _context):
    arguments = event["arguments"]
    filename = PurePath(arguments["filename"]).name
    content_type = arguments["contentType"]
    if not filename or not re.fullmatch(r"[A-Za-z0-9._ -]+", filename):
        raise ValueError("Filename may contain only letters, numbers, spaces, dots, underscores, and hyphens.")
    if content_type not in SUPPORTED_CONTENT_TYPES:
        raise ValueError("Only PDF and plain-text documents are supported.")

    owner_sub = event["identity"]["sub"]
    object_key = f"uploads/{owner_sub}/{uuid.uuid4()}-{filename}"
    upload_url = s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": os.environ["SOURCE_BUCKET"],
            "Key": object_key,
            "ContentType": content_type,
        },
        ExpiresIn=900,
    )
    return {"objectKey": object_key, "uploadUrl": upload_url, "expiresInSeconds": 900}
