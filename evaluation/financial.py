"""Evaluate structured numeric extraction using the app's local SEC cache."""

import json
import sqlite3
from datetime import UTC, date, datetime
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter

from equity_research.config import Settings
from equity_research.sec import Snapshot
from equity_research.workflow import Research

CUTOFF = date(2025, 3, 1)


def run():
    directory = Path(__file__).parent
    cases = json.loads((directory / "financial_cases.json").read_text())
    settings = Settings.load()
    research = Research(settings)

    def cached_fetch(url, **kwargs):
        with sqlite3.connect(settings.data_dir / "sec.sqlite3") as db:
            row = db.execute("SELECT body, fetched FROM cache WHERE url = ?", (url,)).fetchone()
        if row is None:
            raise RuntimeError(f"Missing SEC cache entry: {url}")
        body, fetched = row
        return Snapshot(body, datetime.fromtimestamp(fetched, UTC), True)

    research.sec.fetch = cached_fetch
    results = []
    for case in cases:
        started = perf_counter()
        report = research.company_report(
            case["company"], CUTOFF, "annual", "financial", case["question"],
        )
        row = next(item for item in report["rows"] if item["end"] == case["end"])
        metric = case["metric"]
        value = row["metrics"].get(metric)
        sources = row["sources"].get(metric, [])
        elapsed = (perf_counter() - started) * 1000
        citation_correct = any(
            source["accession"] == case["reference_accession"]
            and source["url"] == case["reference_url"]
            and source["unit"] == case["unit"]
            and str(source["end"]) == case["end"]
            and source["filed"] <= CUTOFF
            and source["value"] == case["expected"]
            for source in sources
        )
        results.append({
            **case, "actual": value, "value_correct": value == case["expected"],
            "citation_correct": citation_correct, "latency_ms": round(elapsed, 2),
        })
    latencies = [result["latency_ms"] for result in results]
    summary = {
        "mode": "local SEC cache; no model, embeddings, or network",
        "as_of": CUTOFF.isoformat(), "cases": len(results),
        "numeric_matches": sum(result["value_correct"] for result in results),
        "reference_citation_matches": sum(result["citation_correct"] for result in results),
        "p50_ms": round(median(latencies), 2),
        "p95_ms": round(quantiles(latencies, n=20, method="inclusive")[-1], 2),
    }
    (directory / "financial_results.json").write_text(
        json.dumps({"summary": summary, "results": results}, indent=2) + "\n",
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    run()
