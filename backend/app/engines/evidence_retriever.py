"""
Evidence Retrieval Engine (RAG Pipeline) for PROMISE.AI.

Chunks report pages intelligently with page-number preservation and retrieves
relevant evidence using hybrid retrieval:
- Semantic vector similarity (ChromaDB + SentenceTransformers when installed,
  otherwise TF-IDF dense cosine similarity via scikit-learn).
- Keyword & numerical token overlap boosting.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, asdict
from typing import Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "will", "aim", "aims",
    "plan", "plans", "our", "are", "was", "were", "have", "has", "had", "into",
    "over", "under", "about", "more", "than", "also", "been", "being", "their",
    "there", "they", "which", "while", "during", "within", "across", "toward",
    "towards", "target", "goal", "commit", "committed", "commitment", "report",
    "annual", "fiscal", "year",
}


@dataclass
class EvidenceChunk:
    chunk_id: str
    text: str
    page: int
    report_title: str
    numbers: list[str]


@dataclass
class RetrievedEvidence:
    excerpt: str
    page: int
    report_title: str
    score: float
    match_type: str  # hybrid | vector | chromadb | keyword

    def to_dict(self) -> dict:
        return asdict(self)


def _extract_numbers(text: str) -> list[str]:
    return re.findall(r"\$?\d[\d,]*(?:\.\d+)?%?", text)


def _tokenize_keywords(text: str) -> set[str]:
    tokens = re.findall(r"[a-zA-Z]{3,}", text.lower())
    return {t for t in tokens if t not in STOPWORDS}


def chunk_pages(
    pages: list[dict],
    report_title: str,
    max_chars: int = 600,
    overlap_chars: int = 120,
) -> list[EvidenceChunk]:
    chunks: list[EvidenceChunk] = []
    idx = 0
    for p in pages:
        page_num = int(p.get("page", 1))
        raw = re.sub(r"\s+", " ", str(p.get("text", ""))).strip()
        if not raw:
            continue

        # Prefer splitting at sentence boundaries for cleaner citations.
        sentences = re.split(r"(?<=[.!?])\s+", raw)
        current = ""
        for sent in sentences:
            if not current:
                current = sent
            elif len(current) + 1 + len(sent) <= max_chars:
                current = f"{current} {sent}"
            else:
                chunks.append(
                    EvidenceChunk(
                        chunk_id=f"{report_title}_p{page_num}_c{idx}",
                        text=current.strip(),
                        page=page_num,
                        report_title=report_title,
                        numbers=_extract_numbers(current),
                    )
                )
                idx += 1
                # Carry tail overlap
                tail = current[-overlap_chars:].strip() if overlap_chars > 0 else ""
                if " " in tail:
                    tail = tail.split(" ", 1)[1]
                current = f"{tail} {sent}".strip() if tail else sent

        if current.strip():
            chunks.append(
                EvidenceChunk(
                    chunk_id=f"{report_title}_p{page_num}_c{idx}",
                    text=current.strip(),
                    page=page_num,
                    report_title=report_title,
                    numbers=_extract_numbers(current),
                )
            )
            idx += 1
    return chunks


class HybridEvidenceIndex:
    """
    Hybrid RAG retriever combining:
    1) Optional ChromaDB + SentenceTransformers semantic store.
    2) TF-IDF n-gram cosine similarity.
    3) Exact keyword & numerical-context boosting.
    """

    def __init__(self, chunks: list[EvidenceChunk], collection_name: Optional[str] = None):
        self.chunks = chunks
        self.collection_name = collection_name
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._tfidf_matrix = None
        self._chroma_collection = None

        if chunks:
            texts = [c.text for c in chunks]
            self._vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                stop_words="english",
                sublinear_tf=True,
                max_features=8000,
            )
            self._tfidf_matrix = self._vectorizer.fit_transform(texts)
            self._try_init_chromadb(collection_name)

    def _try_init_chromadb(self, collection_name: Optional[str]) -> None:
        if not collection_name:
            return
        try:
            import chromadb  # type: ignore

            client = chromadb.Client()
            safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", collection_name)[:60]
            col = client.get_or_create_collection(name=safe_name)
            existing = col.count()
            if existing == 0:
                col.add(
                    ids=[c.chunk_id for c in self.chunks],
                    documents=[c.text for c in self.chunks],
                    metadatas=[
                        {"page": c.page, "report_title": c.report_title}
                        for c in self.chunks
                    ],
                )
            self._chroma_collection = col
            logger.info("ChromaDB collection '%s' initialized with %d chunks.", safe_name, len(self.chunks))
        except Exception as exc:
            logger.debug("ChromaDB unavailable, using TF-IDF hybrid index: %s", exc)
            self._chroma_collection = None

    def retrieve(self, query: str, top_k: int = 4, min_score: float = 0.08) -> list[RetrievedEvidence]:
        if not self.chunks or not query.strip():
            return []

        n = len(self.chunks)
        vec_scores = np.zeros(n, dtype=float)
        match_backend = "hybrid"

        if self._vectorizer is not None and self._tfidf_matrix is not None:
            q_vec = self._vectorizer.transform([query])
            vec_scores = cosine_similarity(q_vec, self._tfidf_matrix).ravel()

        # Optional ChromaDB semantic boost if active.
        if self._chroma_collection is not None:
            try:
                res = self._chroma_collection.query(query_texts=[query], n_results=min(top_k * 2, n))
                ids = res.get("ids", [[]])[0]
                dists = res.get("distances", [[]])[0]
                id_to_idx = {c.chunk_id: i for i, c in enumerate(self.chunks)}
                for cid, dist in zip(ids, dists):
                    if cid in id_to_idx:
                        sim = max(0.0, 1.0 / (1.0 + float(dist)))
                        vec_scores[id_to_idx[cid]] = max(vec_scores[id_to_idx[cid]], sim)
                match_backend = "chromadb"
            except Exception:
                pass

        q_keywords = _tokenize_keywords(query)
        q_nums = set(_extract_numbers(query))

        scored: list[tuple[float, EvidenceChunk]] = []
        for idx, chunk in enumerate(self.chunks):
            c_keywords = _tokenize_keywords(chunk.text)
            kw_overlap = (
                len(q_keywords & c_keywords) / max(1, len(q_keywords))
                if q_keywords
                else 0.0
            )
            num_bonus = 0.08 if (q_nums and (q_nums & set(chunk.numbers))) else 0.0
            # Combined hybrid score
            combined = 0.62 * float(vec_scores[idx]) + 0.30 * kw_overlap + num_bonus
            if combined >= min_score:
                scored.append((round(min(combined, 1.0), 4), chunk))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [
            RetrievedEvidence(
                excerpt=c.text,
                page=c.page,
                report_title=c.report_title,
                score=score,
                match_type=match_backend,
            )
            for score, c in scored[:top_k]
        ]


def build_evidence_index(
    pages: list[dict],
    report_title: str,
    collection_name: Optional[str] = None,
) -> HybridEvidenceIndex:
    chunks = chunk_pages(pages, report_title=report_title)
    return HybridEvidenceIndex(chunks, collection_name=collection_name)
