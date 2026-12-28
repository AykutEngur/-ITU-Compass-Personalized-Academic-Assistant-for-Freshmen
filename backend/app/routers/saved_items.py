import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.models_extra import SavedItem
from app.models_chat import Message

router = APIRouter(prefix="/api/saved-items", tags=["saved items"])

TYPES = {"ANSWER", "COURSE_PLAN", "SCENARIO", "FACULTY_MATCH"}


class SavedItemIn(BaseModel):
    item_type: str
    title: str = Field(min_length=1, max_length=200)
    data: dict


def item_out(item):
    return {
        "saved_item_id": item.saved_item_id,
        "item_type": item.item_type,
        "title": item.title,
        "data": json.loads(item.data),
        "created_at": item.created_at.isoformat(),
    }


def user_items(db, user, limit=None):
    query = select(SavedItem).where(SavedItem.user_id == user.user_id).order_by(SavedItem.created_at.desc(), SavedItem.saved_item_id.desc())
    if limit:
        query = query.limit(limit)
    return db.scalars(query).all()


@router.get("")
def list_items(user: User = Depends(require_student), db: Session = Depends(get_db)):
    return [item_out(i) for i in user_items(db, user)]


@router.post("", status_code=201)
def save_item(data: SavedItemIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    if data.item_type not in TYPES:
        raise HTTPException(status_code=422, detail="Unknown item type")
    message_id = data.data.get("message_id") if data.item_type == "ANSWER" else None
    if message_id is not None:
        message = db.get(Message, message_id) if isinstance(message_id, int) else None
        if message is None or message.sender != "ASSISTANT" or message.conversation.user_id != user.user_id:
            raise HTTPException(status_code=404, detail="Answer not found")
        for existing in user_items(db, user):
            if existing.item_type == "ANSWER" and json.loads(existing.data).get("message_id") == message_id:
                return JSONResponse(status_code=200, content=item_out(existing))
    item = SavedItem(user_id=user.user_id, item_type=data.item_type, title=data.title, data=json.dumps(data.data))
    db.add(item)
    db.commit()
    db.refresh(item)
    return item_out(item)


@router.delete("/{item_id}", status_code=204)
def remove_item(item_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    item = db.get(SavedItem, item_id)
    if item is None or item.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Saved item not found")
    db.delete(item)
    db.commit()
