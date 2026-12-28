from app.services.provenance import official_url
import json
import re
import os
from app.services.embeddings import tokens, EmbeddingError
from sqlalchemy import select, or_

from app.models_docs import SourceDocument, DocumentChunk, DocumentDepartment
from app.services import ai_config
from app.services.embeddings import embed, cosine


def year_in_range(year, year_from, year_to):
    if year_from is not None and year < year_from:
        return False
    if year_to is not None and year > year_to:
        return False
    return True


def applicable_documents(db, department_id, entry_year):
    docs = db.scalars(select(SourceDocument).where(SourceDocument.status.in_(["ACTIVE", "SUPERSEDED"]))).all()
    result = []
    for doc in docs:
        if not official_url(doc.official_url):
            continue
        if not year_in_range(entry_year, doc.entry_year_from, doc.entry_year_to):
            continue
        if doc.applicability_scope == "DEPARTMENT":
            dept_ids = {d.department_id for d in doc.departments}
            if department_id not in dept_ids:
                continue
        result.append(doc)
    return result


def search(db, question, department_id, entry_year, top_k=None, threshold=None):
    top_k = top_k or ai_config.TOP_K
    threshold = ai_config.RELEVANCE_THRESHOLD if threshold is None else threshold
    docs = {d.document_id: d for d in applicable_documents(db, department_id, entry_year)}
    if not docs:
        return []
    query_vec = embed([question])[0]
    chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.document_id.in_(list(docs.keys())))).all()
    scored = []
    # Exact terms prevent unrelated questions matching a hashed vector by collision.
    lexical = not ai_config.EMBEDDING_API_URL and os.getenv("COMPASS_FIXTURES") != "1"
    ignored = {"nasıl", "nedir", "için", "neden", "ne", "hangi", "kaç", "bir", "en", "ve", "mi", "mı", "mu", "mü", "var", "ile", "bu", "hakkın", "ne", "yazıyo"}
    def features(text):
        words = [w for w in tokens(text) if "_" not in w and w not in ignored]
        return set(words), set(zip(words, words[1:]))
    words, pairs = features(question)
    phrase = " ".join(w for w in re.findall(r"\w+", question.lower()) if w[:6] not in ignored)
    for chunk in chunks:
        vector = json.loads(chunk.embedding)
        if len(query_vec) != len(vector):
            raise EmbeddingError("Re-index documents for the selected embedding model")
        score = cosine(query_vec, vector)
        if lexical:
            terms, sequences = features(chunk.content)
            overlap = words & terms
            if len(overlap) < min(2, len(words)) or not overlap:
                continue
            score = (0.65 * len(overlap) / len(words)
                     + 0.25 * len(pairs & sequences) / max(len(pairs), 1)
                     + 0.1 * score)
            if phrase and phrase in " ".join(re.findall(r"\w+", chunk.content.lower())):
                score = 1.0
            if score < 0.30:
                continue
        if score >= threshold:
            scored.append((score, chunk))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {"score": round(score, 3), "chunk": chunk, "document": docs[chunk.document_id]}
        for score, chunk in scored[:top_k]
    ]
