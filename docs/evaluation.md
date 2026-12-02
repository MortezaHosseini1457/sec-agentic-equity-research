# Evaluation

## Recorded portfolio benchmark

Run `python evaluation/financial.py` against a local SEC cache containing Apple and NVIDIA submissions and Company Facts. The script runs the financial service for each of 20 fixed questions. Each value is independently transcribed from the consolidated statements in the linked 10-K. The four fiscal periods come from two issuers, and the five values per period share the same source documents. Questions identify the target metric and period explicitly. This measures structured extraction and provenance, and bypasses natural-language routing.

A numeric hit requires exact agreement in USD or USD per share. A citation hit requires the expected SEC URL, accession, period, unit, value, and an eligible publication date. Measurements include local SQLite reads and financial calculations for each case. They exclude SEC network time, model generation, and UI rendering.

Run `python evaluation/lexical.py` with the NVIDIA FY2025 10-K in the local filing index. BM25 ranks all cached chunks for that accession. A top-five hit must contain both the expected label and the reported figure. The relevance rule is lexical and can miss formatting variants. This is a within-filing BM25 test and leaves hybrid, semantic, and cross-filing recall unmeasured.

[Financial cases](../evaluation/financial_cases.json) ? [Financial results](../evaluation/financial_results.json) ? [Lexical results](../evaluation/lexical_results.json)

The optional `python evaluation/run.py` exercises dense and hybrid retrieval against live SEC sources and loads BGE. Fixture-based regression tests are available with `pytest -q`.
