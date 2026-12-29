import os
from dotenv import load_dotenv

load_dotenv()

LLM_API_URL = os.getenv("LLM_API_URL", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
# 5 s embedding + 9 s LLM + retrieval stays within the 15-second reply target of NFR-05.
LLM_TIMEOUT = float((os.getenv("LLM_TIMEOUT") or "9"))

EMBEDDING_API_URL = os.getenv("EMBEDDING_API_URL", "")
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", "")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_TIMEOUT = float((os.getenv("EMBEDDING_TIMEOUT") or "5"))

# The local keyword-hashing vectors give much lower cosine scores than a real embedding model,
# so each mode has its own default. Both values are provisional and are calibrated on eval/questions.json.
RELEVANCE_THRESHOLD = float(os.getenv("RELEVANCE_THRESHOLD") or ("0.60" if EMBEDDING_API_URL else "0.12"))
TOP_K = int((os.getenv("TOP_K") or "4"))
CONTEXT_MESSAGES = int((os.getenv("CONTEXT_MESSAGES") or "6"))
STORAGE_DIR = os.getenv("STORAGE_DIR", "./storage")


def request_options(max_tokens):
    """GPT-6 models reject max_tokens, and accept temperature 0 only with reasoning switched off."""
    if LLM_MODEL.startswith("gpt-6"):
        return {"max_completion_tokens": max_tokens, "temperature": 0, "reasoning_effort": "none"}
    if LLM_MODEL.startswith("openai/gpt-oss"):
        # gpt-oss (for example on Groq) always reasons first and its reasoning counts against the token limit:
        # without room for it a short call returns an empty answer.
        return {"max_tokens": max_tokens + 1000, "temperature": 0, "reasoning_effort": "low"}
    return {"max_tokens": max_tokens, "temperature": 0}
