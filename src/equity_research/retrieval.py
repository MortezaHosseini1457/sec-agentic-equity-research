"""Persistent per-filing BGE index, metadata filters, and rank fusion."""

import hashlib
import json
import re
from functools import cached_property
from threading import RLock

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from equity_research.config import Settings
from equity_research.sec import Company, Edgar, Filing


def tokens(text):
    return re.findall(r"\w+", text.casefold())


class FilingSearch:
    def __init__(self, sec: Edgar, settings: Settings):
        self.sec = sec
        self.settings = settings
        self.lock = RLock()

    @cached_property
    def embeddings(self):
        import torch
        from langchain_huggingface import HuggingFaceEmbeddings

        requested = self.settings.embedding_device
        device = "cuda" if requested != "cpu" and torch.cuda.is_available() else "cpu"
        return HuggingFaceEmbeddings(
            model_name=self.settings.embedding_model,
            model_kwargs={"device": device},
            encode_kwargs={"normalize_embeddings": True, "batch_size": self.settings.embedding_batch_size},
        )

    def index(self, company: Company, filing: Filing):
        if company.cik != filing.cik:
            raise ValueError("A filing must belong to the requested company.")
        html = self.sec.fetch(filing.url, immutable=True).body
        digest = hashlib.sha256(html).hexdigest()
        settings = self.settings
        signature = json.dumps([
            1, filing.cik, filing.accession, digest, settings.embedding_model, True,
            settings.chunk_max_characters, settings.chunk_new_after, settings.chunk_overlap,
        ])
        cache_key = "local:index:" + hashlib.sha256(signature.encode()).hexdigest()
        with self.lock:
            with self.sec.connect() as db:
                row = db.execute("SELECT body FROM cache WHERE url = ?", (cache_key,)).fetchone()
            if row:
                return json.loads(row[0])
            chunks = self.chunk(company, filing, html, digest)
            vectors = self.embeddings.embed_documents([chunk["text"] for chunk in chunks]) if chunks else []
            payload = chunks, vectors
            with self.sec.connect() as db:
                db.execute(
                    "INSERT OR REPLACE INTO cache VALUES (?, ?, unixepoch())",
                    (cache_key, json.dumps(payload, allow_nan=False)),
                )
            return payload

    def chunk(self, company, filing, html, digest):
        from unstructured.chunking.title import chunk_by_title
        from unstructured.partition.html import partition_html
        from unstructured.partition.md import partition_md

        text = html.decode("utf-8", errors="replace")
        try:
            from edgar.documents import ParsingError, parse_html
        except ImportError:
            raise RuntimeError('The installed EdgarTools version lacks the document parser.') from None
        try:
            markdown = parse_html(text).to_markdown()
            elements = partition_md(text=markdown) if markdown.strip() else partition_html(text=text)
        except (ParsingError, ValueError, TypeError):
            elements = partition_html(text=text)
        sections = {}
        heading = ""
        for element in elements:
            if element.category == "Title":
                heading = element.text
            sections[element.id] = heading
        chunks = chunk_by_title(
            elements, max_characters=self.settings.chunk_max_characters,
            new_after_n_chars=self.settings.chunk_new_after, overlap=self.settings.chunk_overlap,
            combine_text_under_n_chars=0,
        )
        result = []
        for number, chunk in enumerate(chunks):
            if not chunk.text.strip():
                continue
            originals = chunk.metadata.orig_elements or []
            heading = next((sections.get(element.id, "") for element in originals if sections.get(element.id)), "")
            item = re.match(r"Item\s+(\d+[A-Z]?)\b", heading, re.IGNORECASE)
            result.append({
                "chunk_id": f"{company.cik}:{filing.accession}:{digest[:12]}:{number}",
                "text": chunk.text, "ticker": company.ticker, "company_name": company.name,
                "cik": company.cik, "accession": filing.accession, "form": filing.form,
                "filed": filing.filed.isoformat(), "period_end": str(filing.period_end or ""),
                "section_title": heading, "item_number": item[1] if item else None,
                "source_url": filing.url, "document_hash": digest,
            })
        return result

    def search(self, company, filings, query, *, section="", strategy="hybrid"):
        candidates = []
        seen = set()
        for filing in filings:
            chunks, vectors = self.index(company, filing)
            for chunk, vector in zip(chunks, vectors, strict=True):
                key = " ".join(chunk["text"].split())
                if section.casefold() in chunk["section_title"].casefold() and key not in seen:
                    candidates.append((chunk, vector))
                    seen.add(key)
        if not candidates or not tokens(query):
            return []
        rows, vectors = zip(*candidates, strict=True)
        matrix = np.ascontiguousarray(vectors, dtype=np.float32)
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        with self.lock:
            query_vector = np.asarray([self.embeddings.embed_query(query)], dtype=np.float32)
        top = self.settings.retrieval_top_k
        _, semantic = index.search(query_vector, min(len(rows), top * 4))
        if strategy == "semantic":
            return [rows[i] for i in semantic[0][:top]]
        lexical = BM25Okapi([tokens(row["text"]) for row in rows]).get_scores(tokens(query))
        lexical_rank = sorted(np.flatnonzero(lexical > 0), key=lambda i: (-lexical[i], i))[:top * 4]
        scores = {}
        for ranking in (semantic[0], lexical_rank):
            for rank, candidate in enumerate(ranking, 1):
                scores[candidate] = scores.get(candidate, 0) + 1 / (60 + rank)
        return [rows[i] for i in sorted(scores, key=lambda i: (-scores[i], i))[:top]]
