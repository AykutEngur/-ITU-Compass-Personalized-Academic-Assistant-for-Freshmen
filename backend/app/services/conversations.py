import json
from sqlalchemy import select

from app.models import now_utc
from app.models_chat import Conversation, Message, Citation


def get_own_conversation(db, user, conversation_id):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None or conversation.user_id != user.user_id:
        return None
    return conversation


def start_conversation(db, user, first_question):
    title = first_question.strip().replace("\n", " ")
    if len(title) > 60:
        title = title[:57] + "..."
    conversation = Conversation(user_id=user.user_id, title=title)
    db.add(conversation)
    db.flush()
    return conversation


def add_message(db, conversation, sender, content, evidence_status=None, citations=None):
    message = Message(
        conversation_id=conversation.conversation_id,
        sender=sender,
        content=content,
        evidence_status=evidence_status,
        citations=json.dumps(citations) if citations is not None else None,
    )
    db.add(message)
    conversation.last_activity = now_utc()
    db.flush()
    if evidence_status == "SUPPORTED" and citations:
        for c in citations:
            for page in c.get("pages", []):
                db.add(Citation(message_id=message.message_id, document_id=c["document_id"],
                                page_number=page, citation_number=c.get("number", 0)))
        db.flush()
    return message


def message_out(message):
    return {
        "message_id": message.message_id,
        "sender": message.sender,
        "content": message.content,
        "evidence_status": message.evidence_status,
        "citations": json.loads(message.citations) if message.citations else [],
        "created_at": message.created_at.isoformat(),
    }


def list_conversations(db, user, limit=None):
    query = select(Conversation).where(Conversation.user_id == user.user_id).order_by(Conversation.last_activity.desc())
    if limit:
        query = query.limit(limit)
    return db.scalars(query).all()
