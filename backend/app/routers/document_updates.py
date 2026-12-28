from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import User
from app.models_docs import SourceDocument
from app.services.indexing import process_document
from app.services.document_versions import archive

router = APIRouter(prefix="/api/admin/documents", tags=["document updates"])


def get_document(db, document_id):
    document = db.get(SourceDocument, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.post("/{document_id}/retry")
def retry(document_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    document = get_document(db, document_id)
    if document.status != "FAILED":
        raise HTTPException(status_code=409, detail="Only failed documents can be processed again")
    process_document(db, document)
    return {"document_id": document.document_id, "status": document.status, "failure_reason": document.failure_reason}


@router.post("/{document_id}/archive")
def archive_document(document_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    document = get_document(db, document_id)
    if document.status == "ARCHIVED":
        raise HTTPException(status_code=409, detail="This document is already archived")
    archive(db, document)
    return {"document_id": document.document_id, "status": document.status}
