"""Run the fixed numeric and filing-ranking checks against official SEC data."""

import json
from datetime import date
from pathlib import Path
from time import perf_counter

from equity_research.config import Settings
from equity_research.retrieval import FilingSearch
from equity_research.workflow import Research


def run():
    settings = Settings.load()
    research = Research(settings)
    search = FilingSearch(research.sec, settings)
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    for case in cases:
        started = perf_counter()
        cutoff = date.fromisoformat(case["cutoff"])
        company = research.sec.resolve(case["company"])
        filings, snapshot = research.sec.filings(company, cutoff)
        if snapshot.stale:
            raise RuntimeError("The benchmark requires verified SEC metadata.")
        annuals = [f for f in filings if f.form == "10-K"][:3]
        if case["accession"] not in {f.accession for f in annuals}:
            raise RuntimeError("The benchmark filing is missing from the candidate set.")
        result = {"question": case["question"]}
        for strategy in ("semantic", "hybrid"):
            hits = search.search(company, annuals, case["query"], strategy=strategy)
            rank = next((i for i, hit in enumerate(hits, 1)
                         if hit["accession"] == case["accession"]), None)
            result[strategy] = {"filing_recall_at_k": int(rank is not None),
                                "filing_reciprocal_rank": 1 / rank if rank else 0}
        report = research.company_report(case["company"], cutoff, "annual", "financial", case["query"])
        row = next((row for row in report["rows"] if row["end"] == case["end"]), {})
        value = row.get("metrics", {}).get("revenue")
        sources = row.get("sources", {}).get("revenue", [])
        result["structured"] = {
            "numeric_match": value == case["value"],
            "accession_match": any(source["accession"] == case["accession"] for source in sources),
        }
        result["seconds"] = round(perf_counter() - started, 3)
        print(json.dumps(result))


if __name__ == "__main__":
    run()
