import os
from unittest.mock import Mock

import job_starter


def test_eventbridge_upload_creates_owned_job(monkeypatch):
    table = Mock()
    executions = Mock()
    monkeypatch.setattr(job_starter, "jobs_table", lambda: table)
    monkeypatch.setattr(job_starter, "stepfunctions", executions)
    monkeypatch.setattr(job_starter, "new_job_id", lambda: "job-123")
    monkeypatch.setattr(job_starter, "now_epoch", lambda: 100)
    monkeypatch.setenv("STATE_MACHINE_ARN", "arn:aws:states:region:account:stateMachine:demo")

    result = job_starter.handler(
        {"source": "aws.s3", "detail": {"bucket": {"name": "source"}, "object": {"key": "uploads/user-1/file.txt"}}},
        None,
    )

    assert result == {"jobIds": ["job-123"]}
    assert table.put_item.call_args.kwargs["Item"]["ownerSub"] == "user-1"
    assert executions.start_execution.called
