# Implementation plan

The legacy README, requirements, Python script, and Colab source were inspected at revision 1548dab1449873787520827d163e648edd498848. The prototype ingests a single NVIDIA 10-K, chunks Markdown by title, builds a transient BGE/FAISS store, and prompts Dahl with five hits. It exposes identity or credential configuration inline and leaves period eligibility, financial calculations and provenance to the prompt. No license file was visible in the reference checkout. The new implementation uses independent code.

The legacy script and notebook both specify DeepSeek-V4-Flash-0731. The project brief lists GLM in one section and DeepSeek elsewhere. The portfolio release uses zai-org/GLM-5.3-Flash as requested. Dahl feature support needs a live probe with a rotated key. The chapter 6 companion notebooks show tool-enabled equity research and typed event-driven comparison. The comparative example separates extraction, modeling, analysis and memo rendering. This implementation uses LangGraph fan-out and official SEC facts in place of fixed PDF decks and LlamaIndex events.

1. Establish the official SEC service, publication cutoffs, cache and deterministic financial tests.
2. Add per-filing retrieval artifacts and compare semantic ranking with hybrid ranking.
3. Add structured JSON planning, citation validation and bounded retry in LangGraph.
4. Add comparison fan-out and period/currency validation.
5. Connect the Streamlit workstation and export formats.
6. Verify Python 3.11 dependencies, run fixtures and opt-in integrations, benchmark fixed filings, and prepare Colab and release documentation.

## Delivery status

- SEC and finance foundation implemented. The fixture foundation passed on Python 3.11.
- Retrieval and LangGraph workflows implemented with mocked integration tests.
- Streamlit views, charts, report exports and Colab notebook added.
- An initial fixed numeric benchmark and opt-in SEC and Dahl verification commands are available.
- Remaining work includes richer comparative interpretation, broader benchmark coverage, independent claim-evidence scoring, persistent conversation storage and live validation with configured credentials.
