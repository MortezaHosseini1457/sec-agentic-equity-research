from datetime import date

from equity_research.config import Settings
from equity_research.retrieval import FilingSearch
from equity_research.sec import Company, Edgar, Filing


class FixedEmbeddings:
    calls = 0

    def embed_documents(self, texts):
        self.calls += 1
        return [[1.0, 0.0] if "customer" in text.lower() else [0.0, 1.0] for text in texts]

    def embed_query(self, query):
        return [1.0, 0.0]


def test_ingestion_reuses_cached_vectors_and_preserves_citations(tmp_path, monkeypatch):
    settings = Settings(sec_identity="Fixture analyst@example.com", data_dir=tmp_path)
    sec = Edgar(settings.sec_identity, tmp_path)
    downloads = []

    def download(url):
        downloads.append(url)
        return b"<html><body><h1>Item 1A. Risk Factors</h1><p>Our customer concentration creates material business risk.</p></body></html>"

    monkeypatch.setattr(sec, "_download", download)
    search = FilingSearch(sec, settings)
    search.embeddings = FixedEmbeddings()
    company = Company("0000000001", "TEST", "Fixture")
    filing = Filing(company.cik, "0000000001-25-000001", "10-K", date(2025, 2, 1),
                    date(2024, 12, 31), "test.htm")
    first = search.search(company, [filing], "customer concentration")
    second = search.search(company, [filing], "customer concentration")
    assert first == second
    assert len(downloads) == 1
    assert search.embeddings.calls == 1
    assert "customer concentration" in first[0]["text"].lower()
    assert first[0]["source_url"] == filing.url
    assert first[0]["cik"] == company.cik
    assert first[0]["document_hash"]
