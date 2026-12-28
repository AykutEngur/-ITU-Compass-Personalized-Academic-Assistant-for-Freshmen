import hashlib
import math
import re
import httpx

from app.services import ai_config

DIM = 512
STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are", "be", "by", "with", "at", "as",
    "it", "this", "that", "can", "i", "my", "do", "does", "what", "how", "if", "from", "who", "when", "which",
    "will", "shall", "not", "no", "their", "his", "her", "they", "you", "your", "me", "we", "our", "there",
}


class EmbeddingError(Exception):
    pass


def tokens(text):
    words = re.findall(r"[a-zçğıöşü0-9]+", text.lower())
    words = [w for w in words if w not in STOPWORDS and len(w) > 1]
    stems = [w[:6] for w in words]
    return stems + [a + "_" + b for a, b in zip(stems, stems[1:])]


def local_embedding(text):
    vec = [0.0] * DIM
    counts = {}
    for tok in tokens(text):
        counts[tok] = counts.get(tok, 0) + 1
    for tok, n in counts.items():
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        weight = 1.0 + math.log(n)
        vec[h % DIM] += weight if "_" not in tok else weight * 0.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def remote_embeddings(texts):
    try:
        res = httpx.post(
            ai_config.EMBEDDING_API_URL,
            headers={"Authorization": f"Bearer {ai_config.EMBEDDING_API_KEY}"},
            json={"model": ai_config.EMBEDDING_MODEL, "input": texts},
            timeout=ai_config.EMBEDDING_TIMEOUT,
        )
        res.raise_for_status()
        data = res.json()["data"]
        if len(data) != len(texts):
            raise ValueError("Incomplete response")
        vectors = [item["embedding"] for item in sorted(data, key=lambda item: item.get("index", 0))]
        if not all(vectors) or len({len(v) for v in vectors}) != 1:
            raise ValueError("Invalid vectors")
        return vectors
    except Exception as e:
        raise EmbeddingError("Embedding service unavailable or invalid response") from e


def embed(texts):
    if ai_config.EMBEDDING_API_URL:
        return remote_embeddings(texts)
    return [local_embedding(t) for t in texts]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)
