# SEC Agentic Equity Research

A Streamlit workspace for researching public companies through SEC filings. Calculate fundamentals from XBRL, explore filing disclosures, and compare companies with source citations and explicit reporting periods.

[**Live Demo**](https://sec-agentic-equity-research-unbngt4ejvxmfvvqrf58kb.streamlit.app/) · [Run locally](#run-locally) ? [Research examples](#research-examples) ? [Community Cloud deployment](docs/deployment.md)

## Features

- **Research Chat** routes financial questions to deterministic calculations and disclosure questions to SEC filing retrieval.
- **Company Analysis** shows financial statements, historical trends, and evidence from original filings.
- **Compare Companies** runs independent LangGraph branches, flags mismatched periods or currencies, and exports Markdown, JSON, and CSV.
- **Point-in-time research** filters by filing publication date and tracks source accessions. SQLite caches documents and embeddings.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit] --> G[LangGraph]
    G --> R[SEC company resolution]
    R --> X[Company Facts / XBRL]
    R --> F[EDGAR filing HTML]
    X --> M[Python financial calculations]
    F --> H[Unstructured / BGE / FAISS + BM25]
    H --> V[Quote selection and validation]
    M --> O[Reports, charts and citations]
    V --> O
    R <--> C[(SQLite cache)]
    H <--> C
```

The diagrams below are generated from the compiled LangGraph workflows.

### Research Chat

```mermaid
graph TD;
	__start__ --> supervisor;
	supervisor -.-> both;
	supervisor -.-> filings;
	supervisor -.-> financial;
	both --> __end__;
	filings --> __end__;
	financial --> __end__;
```

### Company Comparison

```mermaid
graph TD;
	__start__ --> plan_comparison;
	company_research --> compare;
	plan_comparison -.-> company_research;
	compare --> __end__;
```

**Stack** ? Python 3.11, Streamlit, LangChain, LangGraph, EdgarTools, Unstructured, BGE, FAISS, BM25, SQLite, Plotly, and pytest. Narrative synthesis uses `zai-org/GLM-5.3-Flash` via Dahl when configured.

## Run locally

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

On macOS or Linux, use `python3.11 -m venv .venv`, `source .venv/bin/activate`, and `cp .env.example .env`.

Set `SEC_IDENTITY` to a name and contact email in `.env`. Add `DAHL_API_KEY` for model-assisted planning and qualitative synthesis. Run `streamlit run app.py` and open the local address it prints. The first narrative query may download the local BGE model.

## Research examples

The financial examples use previously retrieved official SEC data and an as-of date of 2025-03-01. The qualitative example is a direct review of the filing.

| Use case | Result and SEC evidence | Walkthrough |
| --- | --- | --- |
| Quantitative analysis | Apple fiscal 2024 operating margin was **31.51%**. [SEC filing](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) | [Calculation](examples/aapl-profitability.md) |
| Qualitative filing research | Apple disclosed manufacturing concentration among a small group of outsourcing partners. [Apple 2024 Form 10-K, Item 1A](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) | [Risk disclosure](examples/aapl-supply-chain-risk.md) |
| Multi-company comparison | Apple reported **$391.035B** and NVIDIA reported **$130.497B** over different fiscal windows. [SEC filing](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) ? [SEC filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm) | [Period comparison](examples/aapl-nvda-comparison.md) |
| Financial Q&A | Research Chat returned Apple annual revenue of **$391.035B** for the period ended 2024-09-28. [SEC filing](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) | [Prompt and result](examples/aapl-revenue-question.md) |

## Methodology and limits

[Financial methodology](docs/financial_methodology.md) ? [Retrieval](docs/retrieval_methodology.md) ? [Evaluation](docs/evaluation.md) ? [Colab ingestion](notebooks/colab_gpu_ingestion.ipynb)

SEC Company Facts coverage varies by issuer and accounting tag. The app supports financial research and education and does not provide investment advice.
