# Retrieval methodology

Narrative ingestion downloads official filing HTML through the same rate-controlled client as filing metadata. EdgarTools converts the downloaded payload locally when supported. Unstructured partitions the result and uses a title-aware chunking baseline of 1500 characters, a soft threshold of 1200, and a 100-character overlap. The HTML partitioner provides a fallback. Quantitative analysis uses Company Facts because converted filing tables can lose layout and scope.

Cached chunks and normalized embeddings are keyed by CIK, accession, document hash, embedding model and chunk configuration. Raw responses and derived artifacts use separate keys in SQLite. Retrieval deduplicates normalized text, applies section filtering before ranking, and builds an in-memory FAISS inner-product index over eligible vectors. It combines lexical BM25 and FAISS rankings using reciprocal rank fusion. The user can reach the original filing from every retrieved excerpt.

Dahl can select an exact substring from a retrieved chunk. Validation checks chunk ID and verbatim text. If Dahl is unavailable, the interface labels the results as ranked excerpts. Filing documents are untrusted content, and quoted text has no ability to invoke tools or dictate graph control.
