from pathlib import Path
from unittest.mock import patch

import pytest
import sqlalchemy as sa
from celery.exceptions import Retry

from worker import frames, ingest


def test_retry_transient():
    with (
        patch("worker.process", side_effect=sa.exc.OperationalError("query", {}, Exception())),
        patch.object(ingest, "retry", side_effect=Retry()) as retry,
    ):
        with pytest.raises(Retry):
            ingest.run(2147483500)
        retry.assert_called_once_with(countdown=5)
        assert ingest.max_retries == 3


def test_xlsx_preview():
    raw = (Path(__file__).resolve().parents[2] / "database/samples/ventas.xlsx").read_bytes()
    df = next(frames(raw, "ventas.xlsx", True))
    assert df.iloc[0]["referencia"] == "EX-1"


def test_extension_spoof():
    with pytest.raises(ValueError):
        next(frames(b"PK\\x00", "sales.csv"))
