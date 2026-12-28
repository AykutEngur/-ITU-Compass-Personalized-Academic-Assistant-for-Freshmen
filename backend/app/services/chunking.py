import re


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def chunk_page(text, max_words=120, overlap_sentences=1):
    sentences = split_sentences(text)
    chunks = []
    current = []
    count = 0
    for sentence in sentences:
        words = len(sentence.split())
        if current and count + words > max_words:
            chunks.append(" ".join(current))
            current = current[-overlap_sentences:] if overlap_sentences else []
            count = sum(len(s.split()) for s in current)
        current.append(sentence)
        count += words
    if current:
        chunks.append(" ".join(current))
    return chunks


def chunk_pages(pages):
    result = []
    for page_number, text in pages:
        for i, chunk in enumerate(chunk_page(text)):
            result.append({"page_number": page_number, "chunk_index": i, "content": chunk})
    return result
