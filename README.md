# SEC Agentic Equity Research

A Streamlit workspace for researching public companies through SEC filings. Calculate fundamentals from XBRL, explore filing disclosures, and compare companies with source citations and explicit reporting periods.

[**Live Demo**](https://sec-agentic-equity-research-unbngt4ejvxmfvvqrf58kb.streamlit.app/) | [Quick start](#quick-start) | [Research examples](#research-examples) | [Community Cloud deployment](docs/deployment.md)

![Streamlit navigation through Overview, Research Chat, and Compare Companies](docs/assets/streamlit-demo.gif)

[View the full-size Overview screenshot](docs/assets/streamlit-overview.png)

## Features

- **Research Chat** routes financial questions to deterministic calculations and disclosure questions to SEC filing retrieval.
- **Company Analysis** shows financial statements, historical trends, and evidence from original filings.
- **Compare Companies** runs independent LangGraph branches, flags mismatched periods or currencies, summarizes supported differences with SEC links, and exports Markdown, JSON, and CSV.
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
	compare --> synthesize;
	plan_comparison -.-> company_research;
	synthesize --> __end__;
```

**Stack** ? Python 3.11, Streamlit, LangChain, LangGraph, EdgarTools, Unstructured, BGE, FAISS, BM25, SQLite, Plotly, and pytest. The optional model client uses an OpenAI-compatible endpoint. The bundled defaults point to GLM-5.3-Flash on Dahl.

## Quick start

[Open the live Streamlit demo](https://sec-agentic-equity-research-unbngt4ejvxmfvvqrf58kb.streamlit.app/). Open **Research Chat**, enter `AAPL` as the company, and ask "Latest annual revenue?"

### Install locally

On macOS or Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
cp .env.example .env
streamlit run app.py
```

On Windows, use `py -3.11 -m venv .venv`, `.\.venv\Scripts\Activate.ps1`, and `Copy-Item .env.example .env`.

Set `SEC_IDENTITY` to a name and contact email in `.env` before starting. Structured financial research works without a model key. For model-assisted research, set `LLM_BASE_URL` to an OpenAI-compatible endpoint, `LLM_MODEL` to a model available on that endpoint, and `LLM_API_KEY` to its key. The first narrative query may download the local BGE model.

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

## Evaluation

| Measure | Result | Scope |
| --- | ---: | --- |
| Exact numeric match | 20/20 | Apple and NVIDIA 10-K values, four company-period pairs |
| Reference citation match | 20/20 | Accession, link, period, publication cutoff, unit, and value |
| BM25 Hit@5 | 2/4 | Four questions over 472 indexed chunks from one NVIDIA 10-K |
| Financial path P50 / P95 | 147.97 / 199.45 ms | Local SEC cache, with no network or model calls |

These figures characterize a small fixed benchmark. [Methodology and reproduction](docs/evaluation.md) ? [Per-case financial results](evaluation/financial_results.json) ? [Per-query retrieval results](evaluation/lexical_results.json)

## Methodology and limits

[Financial methodology](docs/financial_methodology.md) ? [Retrieval](docs/retrieval_methodology.md) ? [Evaluation](docs/evaluation.md) ? [Colab ingestion](notebooks/colab_gpu_ingestion.ipynb)

SEC Company Facts coverage varies by issuer and accounting tag. The app supports financial research and education and does not provide investment advice.

## License

[MIT](LICENSE)
