"""Shared helpers for the document processing Lambda functions."""

from __future__ import annotations

import json
import os
import time
import uuid
from decimal import Decimal
from typing import Any

import boto3

_dynamodb = boto3.resource("dynamodb")


def jobs_table():
    return _dynamodb.Table(os.environ["JOBS_TABLE"])


def now_epoch() -> int:
    return int(time.time())


def new_job_id() -> str:
    return str(uuid.uuid4())


def to_json(value: Any) -> str:
    """Serialize DynamoDB values safely when returning an API response."""
    return json.dumps(value, default=lambda item: float(item) if isinstance(item, Decimal) else str(item))

