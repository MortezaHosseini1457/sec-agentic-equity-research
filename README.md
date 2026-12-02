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

These answers were captured by submitting questions through the actual Streamlit **Research Chat** widget. To reproduce them, set **As of** to **2025-03-01**, put the ticker in **Company override**, and submit the prompt.

| Company | Prompt | App answer | Period ended | SEC evidence |
| --- | --- | ---: | --- | --- |
| AAPL | Latest annual revenue? | 391,035,000,000.00 USD | 2024-09-28 | [10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) |
| AAPL | Latest quarterly net sales? | 124,300,000,000.00 USD | 2024-12-28 | [10-Q](https://www.sec.gov/Archives/edgar/data/320193/000032019325000008/aapl-20241228.htm) |
| NVDA | Latest annual revenue? | 130,497,000,000.00 USD | 2025-01-26 | [10-K](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm) |
| NVDA | Latest quarterly revenue? | 35,082,000,000.00 USD | 2024-10-27 | [10-Q](https://www.sec.gov/Archives/edgar/data/1045810/000104581024000316/nvda-20241027.htm) |

[Full chat transcripts and filing accessions](examples/research-chat-transcripts.md)

More walkthroughs cover [Apple's operating margin](examples/aapl-profitability.md), [manufacturing concentration](examples/aapl-supply-chain-risk.md), and [Apple and NVIDIA's different fiscal windows](examples/aapl-nvda-comparison.md).

## Methodology and limits

[Financial methodology](docs/financial_methodology.md) ? [Retrieval](docs/retrieval_methodology.md) ? [Evaluation](docs/evaluation.md) ? [Colab ingestion](notebooks/colab_gpu_ingestion.ipynb)

SEC Company Facts coverage varies by issuer and accounting tag. The app supports financial research and education and does not provide investment advice.
