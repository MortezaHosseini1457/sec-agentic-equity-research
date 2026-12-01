import json
from types import SimpleNamespace

from equity_research.config import Settings
from equity_research.workflow import Findings, Research


class MockModel:
    def __init__(self, replies):
        self.replies = iter(replies)

    def invoke(self, messages):
        return SimpleNamespace(content=next(self.replies))


def research_for(tmp_path, model=None):
    settings = Settings(sec_identity="Fixture analyst@example.com", data_dir=tmp_path)
    return Research(settings, model)


def test_validation_retries(tmp_path):
    mock = MockModel(["broken", json.dumps({"evidence": []})])
    research = research_for(tmp_path, mock)
    assert research.parse(Findings, "Test", {}).evidence == []


def test_comparison_sync_and_partial_failure(tmp_path, monkeypatch):
    research = research_for(tmp_path)

    def report(identifier, *args):
        if identifier == "BAD":
            return {"identifier": identifier, "rows": [], "error": "Unavailable"}
        return {"company": {"cik": "1", "ticker": identifier}, "rows": [{
            "start": "2024-01-01", "end": "2024-12-31", "currency": "USD", "period": "annual",
        }]}

    monkeypatch.setattr(research, "company_report", report)
    result = research.compare.invoke({"companies": ["FIRST", "BAD"], "cutoff": "2025-01-01", "period": "annual"})
    assert len(result["reports"]) == 2
    assert len(result["comparison"]) == 1
    assert "two successful" in result["warnings"][0]


def test_chat_followup_and_isolation(tmp_path, monkeypatch):
    research = research_for(tmp_path)

    def report(identifier, cutoff, period, path, query, refresh):
        return {"identifier": identifier, "period": period, "rows": []}

    monkeypatch.setattr(research, "company_report", report)
    first = {"configurable": {"thread_id": "first"}}
    other = {"configurable": {"thread_id": "other"}}
    payload = {"question": "Latest quarterly revenue?", "cutoff": "2025-01-01"}
    result = research.chat.invoke({**payload, "company": "AAPL"}, first)
    assert result["reports"][-1] ["period"] == "quarter"
    assert research.chat.invoke({**payload, "company": ""}, first)["reports"][-1]["identifier"] == "AAPL"
    assert research.chat.invoke({**payload, "company": ""}, other)["reports"][-1]["identifier"] == ""

def test_numeric_question_uses_sec_facts_and_accession(tmp_path, monkeypatch):
    research = research_for(tmp_path)
    accession = "0000000001-25-000001"
    listing = {"0": {"cik_str": 1, "ticker": "TEST", "title": "Fixture"}}
    submissions = {"sic": "3500", "filings": {"recent": {
        "accessionNumber": [accession], "form": ["10-Q"], "filingDate": ["2025-05-01"],
        "reportDate": ["2025-03-31"], "primaryDocument": ["report.htm"],
    }}}
    facts = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [{
        "val": 1234, "accn": accession, "start": "2025-01-01", "end": "2025-03-31",
        "filed": "2025-05-01", "form": "10-Q",
    }]}}}}}

    def download(url):
        payload = listing if url.endswith("company_tickers.json") else (
            facts if "companyfacts" in url else submissions
        )
        return json.dumps(payload).encode()

    monkeypatch.setattr(research.sec, "_download", download)
    report = research.chat.invoke(
        {"company": "TEST", "question": "Latest quarterly revenue?", "cutoff": "2025-05-02"},
        {"configurable": {"thread_id": "numeric-fixture"}},
    )["reports"][0]
    assert report["answer_metric"] == "revenue"
    row = report["answer_row"]
    assert row["metrics"]["revenue"] == 1234
    assert row["sources"]["revenue"][0]["url"].endswith("/1/000000000125000001/report.htm")
    assert research._search is None
