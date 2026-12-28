import json
from pathlib import Path

from app.models_docs import DocumentChunk
from app.services.pdf_text import extract_pages, PdfError
from app.services.chunking import chunk_pages
from app.services.embeddings import embed, EmbeddingError
from app.services.document_versions import on_activated


def process_document(db, document):
    document.status = "PROCESSING"
    document.failure_reason = None
    document.chunks.clear()
    db.commit()
    try:
        if document.storage_path.endswith(".sections.json"):
            pages = json.loads(Path(document.storage_path).read_text())
        else:
            pages = extract_pages(document.storage_path)
        chunks = chunk_pages(pages)
        vectors = embed([c["content"] for c in chunks])
        if not chunks or len(vectors) != len(chunks) or not all(vectors):
            raise EmbeddingError("Embedding service returned incomplete data")
    except (PdfError, EmbeddingError) as e:
        document.status = "FAILED"
        document.failure_reason = str(e)[:500]
        db.commit()
        return False
    except FileNotFoundError:
        document.status = "FAILED"
        document.failure_reason = "The stored file was not found"
        db.commit()
        return False

    for c, vec in zip(chunks, vectors):
        document.chunks.append(DocumentChunk(
            page_number=c["page_number"],
            chunk_index=c["chunk_index"],
            content=c["content"],
            embedding=json.dumps(vec),
        ))
    document.status = "ACTIVE"
    document.failure_reason = None
    on_activated(db, document)
    db.commit()
    return True
