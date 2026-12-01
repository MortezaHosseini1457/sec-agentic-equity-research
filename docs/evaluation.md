# Evaluation

Fixture tests cover cutoff eligibility, amended filings, deterministic arithmetic, missing input handling, cache fallback, routing, branch synchronization and session isolation. Run with `pytest -q`.

For a fixed filing set, use `FilingSearch.search(..., strategy="semantic")` for the dense top-k baseline and the default search for hybrid ranking. Use the same candidate filings and model for each. The graph adds Company Facts and evidence validation. The original implementation also used five dense hits, so set `RETRIEVAL_TOP_K=5` for both retrieval runs when reproducing that cutoff.

Run the initial fixed benchmark with `python evaluation/run.py`. The three numbers were checked against the Apple 2024 and NVIDIA 2025 consolidated statements. Filing-level scores and numeric matches are computed per case. Live measurements and qualitative or ambiguous cases remain pending. Evaluate acceptable accessions and relevant chunk ranks separately from numeric results, citation correctness and abstention. For timing, take separate cold and warm cache measurements. Record model-call counts and token usage from actual provider responses.
