import pytest

from fastapi import HTTPException
from concurrent.futures import ThreadPoolExecutor
from backend import usage


@pytest.fixture(autouse=True)
def configure_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        usage,
        "DB_PATH",
        tmp_path / "test_usage.db",
    )

    monkeypatch.setattr(
        usage,
        "MAX_DAILY_ROWS",
        10,
    )

    usage.initialize()


def test_initial_usage():
    assert usage.get_usage()["used"] == 0


def test_reservation():
    usage.reserve_rows(3)
    assert usage.get_usage()["used"] == 3


def test_exact_limit():
    usage.reserve_rows(10)
    assert usage.get_usage()["remaining"] == 0


def test_quota_rejection():
    usage.reserve_rows(10)

    with pytest.raises(HTTPException) as error:
        usage.reserve_rows(1)

    assert error.value.status_code == 429


def test_negative_reservation():
    with pytest.raises(ValueError):
        usage.reserve_rows(-1)


def test_transaction_rollback():
    usage.reserve_rows(8)

    with pytest.raises(HTTPException):
        usage.reserve_rows(3)

    assert usage.get_usage()["used"] == 8


def test_persistence():
    usage.reserve_rows(4)
    usage.initialize()

    assert usage.get_usage()["used"] == 4


def test_daily_reset(monkeypatch):
    usage.reserve_rows(8)

    monkeypatch.setattr(
        usage,
        "current_date",
        lambda: "2099-01-01",
    )

    assert usage.get_usage()["used"] == 0


def test_concurrent_reservations():
    def attempt():
        try:
            usage.reserve_rows(1)
            return True
        except HTTPException:
            return False

    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(
            executor.map(
                lambda _: attempt(),
                range(20),
            )
        )

    assert sum(results) == 10
    assert usage.get_usage()["used"] == 10
