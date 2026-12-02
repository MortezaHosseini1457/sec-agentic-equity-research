"""Run a lightweight lexical retrieval benchmark on cached NVIDIA filing chunks."""

import json
import sqlite3
from pathlib import Path
from time import perf_counter

from rank_bm25 import BM25Okapi

from equity_research.config import Settings
from equity_research.retrieval import tokens

ACCESSION = "0001045810-25-000023"
CASES = (
    ("What was total revenue?", "revenue", "130497"),
    ("What was gross profit?", "gross profit", "97858"),
    ("How much operating income did NVIDIA report?", "operating income", "81453"),
    ("What was net income?", "net income", "72880"),
)


def run():
    with sqlite3.connect(Settings.load().data_dir / "sec.sqlite3") as db:
        records = db.execute("SELECT body FROM cache WHERE url LIKE 'local:index:%'").fetchall()
    chunks = {}
    for body, in records:
        for chunk in json.loads(body)[0]:
            if chunk["accession"] == ACCESSION:
                chunks[chunk["chunk_id"]] = chunk["text"]
    if not chunks:
        raise RuntimeError(f"No indexed chunks for {ACCESSION}.")
    documents = [chunks[key] for key in sorted(chunks)]
    index = BM25Okapi([tokens(text) for text in documents])
    results = []
    for query, label, amount in CASES:
        started = perf_counter()
        scores = index.get_scores(tokens(query))
        top = sorted(range(len(scores)), key=lambda idx: (-scores[idx], idx))[:5]
        elapsed = (perf_counter() - started) * 1000
        matches = [
            rank for rank, idx in enumerate(top, 1)
            if label in " ".join(tokens(documents[idx]))
            and amount in tokens(documents[idx].replace(",", ""))
        ]
        results.append({"question": query, "label": label, "amount_millions": amount,
                        "first_hit_rank": next(iter(matches), None), "latency_ms": round(elapsed, 2)})
    report = {"method": "BM25 over unmodified cached chunks", "accession": ACCESSION,
              "chunks": len(chunks), "k": 5, "hits": sum(row["first_hit_rank"] is not None for row in results),
              "cases": len(results), "results": results}
    Path(__file__).with_name("lexical_results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
