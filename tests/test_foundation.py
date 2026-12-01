import json
from datetime import date

import pytest

from equity_research.finance import calculate, normalize
from equity_research.sec import Edgar, SecUnavailable, parse_filings, resolve_listing


def test_company_resolution_and_ambiguity():
    listing = [
        {"cik_str": 1, "ticker": "AA", "title": "Alpha Inc"},
        {"cik_str": 2, "ticker": "AAB", "title": "Alpha Beta Inc"},
    ]
    assert resolve_listing("aa", listing).cik == "0000000001"
    assert resolve_listing("Alpha Inc", listing).ticker == "AA"
    with pytest.raises(ValueError, match="Ambiguous"):
        resolve_listing("Alpha", listing)


def test_filings_use_publication_cutoff():
    rows = {
        "accessionNumber": ["0000000001-25-000001", "0000000001-25-000002"],
        "form": ["10-Q", "10-Q/A"],
        "filingDate": ["2025-05-01", "2025-06-01"],
        "reportDate": ["2025-03-31", "2025-03-31"],
        "primaryDocument": ["report.htm", "amended.htm"],
    }
    filings = list(parse_filings("0000000001", rows, date(2025, 5, 10)))
    assert len(filings) == 1
    assert filings[0].url.endswith("/1/000000000125000001/report.htm")


def test_refresh_fallback_has_original_timestamp(tmp_path, monkeypatch):
    sec = Edgar("Fixture fixture@example.com", tmp_path)
    monkeypatch.setattr(sec, "_download", lambda url: json.dumps({"name": "Fixture"}).encode())
    assert sec.resolve("1").name == "Fixture"
    original = sec.submissions("0000000001")

    def fail(url):
        raise SecUnavailable("offline")

    monkeypatch.setattr(sec, "_download", fail)
    stale = sec.submissions("0000000001", refresh=True)
    assert stale.stale
    assert stale.retrieved_at == original.retrieved_at


def test_duration_currency_missing_and_restatement():
    def row(value, *, start="2025-04-01", filed="2025-08-01", form="10-Q"):
        return {
            "val": value, "accn": filed, "start": start, "end": "2025-06-30",
            "filed": filed, "form": form,
        }

    payload = {"facts": {"us-gaap": {
        "Revenues": {"units": {
            "USD": [row(100), row(195, start="2025-01-01"),
                    row(120, filed="2025-09-01", form="10-Q/A")],
            "EUR": [row(70)],
        }},
        "GrossProfit": {"units": {"USD": [row(60)]}},
    }}}
    start, end = date(2025, 4, 1), date(2025, 6, 30)
    before = normalize(payload, date(2025, 8, 15))
    after = normalize(payload, date(2025, 9, 15))
    assert {f.period for f in before} == {"quarter", "other_duration"}
    metrics = calculate(before, start, end, "USD")
    assert metrics["gross_margin"].value == 0.6
    assert len(metrics["gross_margin"].sources) == 2
    assert metrics["free_cash_flow"].value is None
    assert calculate(after, start, end, "USD")["gross_margin"].value == 0.5
    assert calculate(after, start, end, "EUR")["gross_margin"].value is None


def test_zero_revenue_has_explanation():
    payload = {"facts": {"us-gaap": {tag: {"units": {"USD": [{
        "val": value, "accn": "accession", "start": "2025-01-01", "end": "2025-03-31",
        "filed": "2025-05-01", "form": "10-Q",
    }]}} for tag, value in (("Revenues", 0), ("GrossProfit", 5))}}}
    facts = normalize(payload, date(2025, 5, 2))
    margin = calculate(facts, date(2025, 1, 1), date(2025, 3, 31), "USD")["gross_margin"]
    assert margin.value is None
    assert "denominator" in margin.reason
