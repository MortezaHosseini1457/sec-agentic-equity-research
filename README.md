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

For the three financial examples, set **As of** to **March 1, 2025** and **Reporting period** to **annual**. The results below came from the app's financial workflows using cached official SEC responses. The qualitative walkthrough pairs a suggested app query with a manually verified filing excerpt.

### 1. Calculate Apple's operating margin

**Question.** How much operating income did Apple earn per dollar of net sales in fiscal 2024?

**In the app.** Open **Company Analysis**, enter `AAPL`, select **Generate company report**, and read the **Operating Margin** KPI.

| Fiscal year ended | Net sales | Operating income | Operating margin |
| --- | ---: | ---: | ---: |
| September 28, 2024 | $391.035B | $123.216B | **31.51%** |

**Interpretation.** Dividing operating income by net sales gives about **31.5 cents of operating income per dollar of sales**. The calculation uses the unrounded filing amounts. [Apple Form 10-K, consolidated statements of operations](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) ? [Calculation details](examples/aapl-profitability.md)

### 2. Trace Apple's manufacturing concentration risk to the filing

**Question.** What risk does Apple disclose about relying on outsourcing partners for manufacturing?

**In the app.** Open **Research Chat**, set **Company override** to `AAPL`, and ask the question above. Open the **Filing evidence** section to inspect retrieved excerpts and their source links.

**Verified filing finding.** Apple reports that a significant share of its manufacturing is concentrated among a small number of outsourcing partners, often in single locations. The company explains that outsourcing reduces its direct control over production and distribution, which can affect its ability to adapt to changing conditions. This finding comes from a manual review of the filing. [Apple Form 10-K, Item 1A](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) ? [Evidence details](examples/aapl-supply-chain-risk.md)

### 3. Compare Apple and NVIDIA with fiscal dates visible

**Question.** What annual revenues had Apple and NVIDIA reported by the cutoff, and do the fiscal windows align?

**In the app.** Open **Compare Companies**, enter `AAPL, NVDA`, and select **Compare companies**. Read the period boundaries in the side-by-side table and check the warning above it.

| Company | Fiscal period | Reported revenue | Source |
| --- | --- | ---: | --- |
| Apple | October 1, 2023 to September 28, 2024 | $391.035B | [Apple Form 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) |
| NVIDIA | January 29, 2024 to January 26, 2025 | $130.497B | [NVIDIA Form 10-K](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm) |

**App output.** ?Selected financial periods or currencies differ. Side-by-side figures require context.? Both amounts are in USD. The warning is triggered by the different fiscal windows. [Comparison details](examples/aapl-nvda-comparison.md)

### 4. Answer an as-of revenue question in Research Chat

**In the app.** Open **Research Chat**, set **Company override** to `AAPL`, and ask:

> Latest annual revenue?

**App output.** **$391.035 billion** for the annual period ended **September 28, 2024**.

The March 1, 2025 cutoff controls which filings were available to answer the question. The period-end date identifies when Apple earned the reported revenue. Use the SEC link in the answer to audit the reported figure. [Apple Form 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) ? [Prompt and result](examples/aapl-revenue-question.md)

## Methodology and limits

[Financial methodology](docs/financial_methodology.md) ? [Retrieval](docs/retrieval_methodology.md) ? [Evaluation](docs/evaluation.md) ? [Colab ingestion](notebooks/colab_gpu_ingestion.ipynb)

SEC Company Facts coverage varies by issuer and accounting tag. The app supports financial research and education and does not provide investment advice.
