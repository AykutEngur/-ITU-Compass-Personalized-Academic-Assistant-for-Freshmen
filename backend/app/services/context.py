from app.services import ai_config


def build_context(db, conversation, limit=None):
    limit = limit or ai_config.CONTEXT_MESSAGES
    messages = [m for m in conversation.messages if m.evidence_status not in ("SERVICE_ERROR",)]
    recent = messages[-limit:] if limit else []
    return [{"sender": m.sender, "content": m.content} for m in recent]


def profile_summary(profile):
    parts = []
    if profile.department:
        parts.append(f"department {profile.department.code}")
    if profile.entry_year:
        parts.append(f"entry year {profile.entry_year}")
    if profile.class_level:
        parts.append(f"class {profile.class_level}")
    return ", ".join(parts)
