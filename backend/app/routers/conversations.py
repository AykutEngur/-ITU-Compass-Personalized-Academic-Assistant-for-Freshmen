from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.services.conversations import get_own_conversation, list_conversations, message_out

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("")
def conversations(user: User = Depends(require_student), db: Session = Depends(get_db)):
    return [
        {"conversation_id": c.conversation_id, "title": c.title, "last_activity": c.last_activity.isoformat()}
        for c in list_conversations(db, user)
    ]


@router.get("/{conversation_id}")
def conversation(conversation_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    conv = get_own_conversation(db, user, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {
        "conversation_id": conv.conversation_id,
        "title": conv.title,
        "messages": [message_out(m) for m in conv.messages],
    }


@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    conv = get_own_conversation(db, user, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
