from sqlalchemy import select

from app.models_docs import SourceDocument


def same_document(a, b):
    if getattr(a, "applicability_scope", None) != getattr(b, "applicability_scope", None):
        return False
    if {d.department_id for d in getattr(a, "departments", ())} != {d.department_id for d in getattr(b, "departments", ())}:
        return False
    return a.title.strip().lower() == b.title.strip().lower() and a.document_type == b.document_type


def on_activated(db, document):
    others = db.scalars(select(SourceDocument).where(
        SourceDocument.status == "ACTIVE",
        SourceDocument.document_id != document.document_id,
    )).all()
    superseded = []
    for other in others:
        if same_document(other, document) and other.publication_date <= document.publication_date:
            other.status = "SUPERSEDED"
            superseded.append(other.document_id)
    return superseded


def archive(db, document):
    document.status = "ARCHIVED"
    db.commit()
