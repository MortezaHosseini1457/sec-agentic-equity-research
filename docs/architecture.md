# Architecture

```mermaid
flowchart TD
    UI[Streamlit] --> Graph[LangGraph]
    Graph --> SEC[SEC company resolution and freshness]
    SEC --> Cache[(SQLite cache)]
    SEC --> Numbers[Point-in-time Company Facts]
    SEC --> Filing[Filing HTML]
    Filing --> Retrieval[Title chunks and BGE]
    Retrieval --> Index[FAISS and BM25]
    Numbers --> Validation[Evidence and period validation]
    Index --> Validation
    Validation --> Report[Research report and exports]
```

Company Facts powers consolidated financial analysis. The narrative branch uses filing excerpts with accession and section metadata. Numeric outputs retain the exact facts used by each calculation. Comparison requires an explicit period and currency match. This diagram describes the target architecture. See the implementation plan for progress.
