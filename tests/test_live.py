"""Opt-in network checks. Regular CI runs without secrets or network."""

import os

import pytest

from equity_research.config import Settings
from equity_research.sec import Edgar


@pytest.mark.skipif(os.getenv("RUN_LIVE_SEC") != "1", reason="Live SEC check is opt-in.")
def test_live_sec(tmp_path):
    settings = Settings.load()
    sec = Edgar(settings.sec_identity, tmp_path)
    company = sec.resolve("AAPL")
    assert company.cik == "0000320193"
    assert sec.company_facts(company.cik, refresh=True).json()["facts"]


@pytest.mark.skipif(os.getenv("RUN_LIVE_DAHL") != "1", reason="Live Dahl check is opt-in.")
def test_live_dahl():
    response = Settings.load().model_client().invoke("Reply with the single word OK.")
    assert response.content
