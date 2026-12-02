import pytest
from fastapi import HTTPException
from backend import main


@pytest.fixture
def job(monkeypatch):
    item = {
        "id": "test-job",
        "status": "complete",
        "processed": 1,
        "retries": 0,
        "rows": [
            {
                "id": 1,
                "text": "Excellent product",
                "status": "error",
                "label": None,
                "error": "Mock failure",
            }
        ],
    }

    monkeypatch.setattr(main, "jobs", {"test-job": item})
    monkeypatch.setattr(main, "launch", lambda job: None)
    monkeypatch.setattr(main, "reserve_rows", lambda count: None)

    return item


@pytest.mark.asyncio
async def test_retry_accepted(job):
    result = await main.retry("test-job")

    assert result["id"] == "test-job"
    assert job["retries"] == 1
    assert job["rows"][0]["status"] == "pending"
    assert job["processed"] == 0


@pytest.mark.asyncio
async def test_retry_limit(job):
    job["retries"] = 2

    with pytest.raises(HTTPException) as error:
        await main.retry("test-job")

    assert error.value.status_code == 429


@pytest.mark.asyncio
async def test_retry_running_job(job):
    job["status"] = "running"

    with pytest.raises(HTTPException) as error:
        await main.retry("test-job")

    assert error.value.status_code == 409


@pytest.mark.asyncio
async def test_no_eligible_rows(job):
    job["rows"][0]["status"] = "complete"

    with pytest.raises(HTTPException) as error:
        await main.retry("test-job")

    assert error.value.status_code == 400


@pytest.mark.asyncio
async def test_retry_respects_quota(job, monkeypatch):
    def reject(count):
        raise HTTPException(429, "Quota exceeded")

    monkeypatch.setattr(main, "reserve_rows", reject)

    with pytest.raises(HTTPException) as error:
        await main.retry("test-job")

    assert error.value.status_code == 429
    assert job["retries"] == 0
    assert job["rows"][0]["status"] == "error"
