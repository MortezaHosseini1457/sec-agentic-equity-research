# SEC Agentic Equity Research

A Streamlit workstation for researching SEC-reporting companies by ticker, name or CIK. Use Company Facts for deterministic fundamentals and original filings for qualitative evidence. Multi-company reports run independent LangGraph branches and flag mismatched periods or currencies.

## Run locally

Install Python 3.11. Use a standard CPU environment for local research. The embedding model is downloaded on the first narrative request.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

On macOS or Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
```

Set `SEC_IDENTITY` to a name and contact email. Set `DAHL_API_KEY` locally for natural-language planning and excerpt selection. The model found in the legacy repository, DeepSeek-V4-Flash-0731, is the default. Override with `LLM_MODEL` if needed.

```bash
streamlit run app.py
pytest -q
ruff check .
```

## Research workflow

```mermaid
flowchart LR
    UI[Streamlit] --> P[LangGraph planning]
    P --> X[SEC Company Facts]
    P --> R[Company-scoped filing search]
    X --> M[Python calculations]
    R --> V[Quote validation]
    M --> O[Tables and reports]
    V --> O
```

Try selecting AAPL and asking for quarterly revenue, or asking about NVIDIA's risk factors. In Compare Companies, enter NVDA and AMD, choose annual or quarter and export the comparison. Comparison charts are suppressed when the latest observations use different dates or currencies.

The [original RAG prototype](https://github.com/MortezaHosseini1457/sec-financial-rag) used a transient dense index for one company. This implementation preserves the local BGE model and title-based chunking, and caches per-filing chunks and vectors in SQLite. FAISS indexes the filtered candidates in memory. Ranked BM25 and semantic results are combined using reciprocal rank fusion with a constant of 60. Citation validation checks that every selected quote exists verbatim in the retrieved chunk.

See [architecture](docs/architecture.md), the [implementation plan](docs/implementation_plan.md), and [financial methodology](docs/financial_methodology.md). The workflow design draws on the research and comparison exercises in Chapter 6 of the [Packt companion repository](https://github.com/PacktPublishing/Python-for-Algorithmic-Trading-Cookbook-Second-Edition).

## Current limitations

The dashboard displays calculated tables and source excerpts. It does not yet produce a full interpretive comparative report or infer every metric and period mentioned in a question. Consolidated SEC facts can omit custom and segment-specific concepts. Instant observations and durations are kept separate. An archived cutoff filters facts by filing date, subject to the historical observations still present in the current SEC feed. Name search covers the ticker map and numeric CIK lookup covers SEC submissions.

The dashboard can use structured data without Dahl credentials. Native tool calling, native structured output, streaming and asynchronous provider behavior require separate Dahl verification. LangGraph status streaming is local. The SQLite cache is local and is excluded from Git. The process limits SEC requests to five starts per second, below the [SEC fair access ceiling](https://www.sec.gov/about/developer-resources). When using multiple processes or hosts, coordinate the aggregate rate.

Run the benchmark with `python evaluation/run.py` and the optional provider probe with
`python evaluation/probe_dahl.py`. See [evaluation](docs/evaluation.md) for the scope of the fixed cases.
Use [the Colab notebook](notebooks/colab_gpu_ingestion.ipynb) to build the embedding cache on a GPU.
Evaluation scores and live integration results are pending. The project is for financial research and education. It does not provide investment advice or market valuations.

## Repository layout

```text
app.py
src/equity_research/
    config.py
    sec.py
    finance.py
    retrieval.py
    workflow.py
tests/
evaluation/
notebooks/
docs/
.github/workflows/
```

## Publish after review

Review local changes and the target repository URL, then stage and commit the reviewed files and push to the intended remote. Check that the local `.env` and `data/` are ignored before committing. A release license must be selected by the repository owner.

```bash
git status --short
git add .env.example .github .gitignore AGENTS.md README.md app.py docs evaluation notebooks pyproject.toml requirements.txt requirements-dev.txt src tests
git commit -m "Build SEC equity research workstation"
git push -u origin main
```
