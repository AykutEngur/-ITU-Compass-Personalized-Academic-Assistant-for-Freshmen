import os
import logging
import re

import httpx

from app.services import ai_config

logger = logging.getLogger("itu_compass.llm")


class LlmUnavailable(Exception):
    pass


SYSTEM_PROMPT = (
    "You are ITU Compass, an academic assistant for Istanbul Technical University students. "
    "Answer ONLY with information from the numbered passages. End every sentence with its supporting passage number before punctuation, like [1]. "
    "If the passages do not contain the answer, reply exactly: INSUFFICIENT. Keep the answer short and clear."
)


def llm_enabled():
    return bool(ai_config.LLM_API_URL)


def build_messages(question, passages, history, profile_summary):
    sources = "\n\n".join(f"[{i + 1}] ({p['document'].title}, page {p['chunk'].page_number}) {p['chunk'].content}" for i, p in enumerate(passages))
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in history:
        messages.append({"role": "user" if m["sender"] == "STUDENT" else "assistant", "content": m["content"]})
    messages.append({
        "role": "user",
        "content": f"Student: {profile_summary}\n\nPassages:\n{sources}\n\nQuestion: {question}",
    })
    return messages


def ask_llm(question, passages, history, profile_summary):
    messages = build_messages(question, passages, history, profile_summary)
    if sum(len(m["content"]) for m in messages) > int(os.getenv("LLM_MAX_CHARS", "18000")):
        raise LlmUnavailable("Request budget exceeded")
    try:
        res = httpx.post(
            ai_config.LLM_API_URL,
            headers={"Authorization": f"Bearer {ai_config.LLM_API_KEY}"},
            json={"model": ai_config.LLM_MODEL, "messages": messages, "max_tokens": 600, "temperature": 0},
            timeout=ai_config.LLM_TIMEOUT,
        )
        if res.status_code == 429:
            raise LlmUnavailable("rate limit")
        res.raise_for_status()
        body = res.json()
        usage = body.get("usage") or {}
        # NFR-17: record the token usage of every request (never the prompt text or the key).
        logger.info("LLM request model=%s prompt_tokens=%s completion_tokens=%s",
                    ai_config.LLM_MODEL, usage.get("prompt_tokens"), usage.get("completion_tokens"))
        return body["choices"][0]["message"]["content"].strip()
    except LlmUnavailable:
        raise
    except Exception as e:
        raise LlmUnavailable(str(e))


def cited_numbers(answer, passage_count):
    """Passage numbers [n] used in the answer that refer to a passage that was actually sent."""
    found = {int(n) for n in re.findall(r"\[(\d{1,6})\]", answer)}
    return sorted(n for n in found if 1 <= n <= passage_count)


def extractive_answer(passages):
    lines = []
    for i, p in enumerate(passages[:2]):
        lines.append(f"{p['chunk'].content} [{i + 1}]")
    return "Here is what the official documents say:\n\n" + "\n\n".join(lines)
