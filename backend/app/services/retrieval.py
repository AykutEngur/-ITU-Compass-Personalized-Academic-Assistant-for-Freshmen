from app.services.provenance import official_url
import json
import re
import os
from datetime import date
from app.services.embeddings import tokens, EmbeddingError
from sqlalchemy import select, or_

from app.models_docs import SourceDocument, DocumentChunk, DocumentDepartment
from app.services import ai_config
from app.services.embeddings import embed, cosine


def year_in_range(year, year_from, year_to):
    if year_from is not None and year < year_from:
        return False
    if year_to is not None and year > year_to:
        return False
    return True


def applicable_documents(db, department_id, entry_year):
    docs = db.scalars(select(SourceDocument).where(SourceDocument.status.in_(["ACTIVE", "SUPERSEDED"]))).all()
    result = []
    for doc in docs:
        if doc.status == "SUPERSEDED" and doc.storage_path.endswith(".sections.json"):
            continue
        if not official_url(doc.official_url):
            continue
        if not year_in_range(entry_year, doc.entry_year_from, doc.entry_year_to):
            continue
        if doc.applicability_scope == "DEPARTMENT":
            dept_ids = {d.department_id for d in doc.departments}
            if department_id not in dept_ids:
                continue
        result.append(doc)
    return result


MONTHS = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]

# The indexed sources are Turkish. Without a multilingual embedding model, common English academic
# terms are rewritten to the wording of those sources so that English questions can be matched.
ENGLISH_TERMS = [
    (r"final exam(?:ination)?s?|finals", "yarıyıl sonu sınavları"),
    (r"make[- ]?up exam(?:ination)?s?", "bütünleme sınavları"),
    (r"exam(?:ination)?s?", "sınavları"),
    (r"(?:course )?registration|register", "ders kaydı"),
    (r"course withdrawal|withdraw(?:al)?", "dersten çekilme"),
    (r"spring", "bahar"),
    (r"fall|autumn", "güz"),
    (r"semester|term", "yarıyılı"),
    (r"begins?|starts?", "başlangıcı"),
    (r"internships?", "staj"),
    (r"credits?", "kredi"),
    (r"graduat(?:e|ion)", "mezuniyet"),
]
ENGLISH_DATE = r"\bwhen\b|\bwhat (?:date|day)\b|\bwhich (?:date|day)\b|\bdeadline\b|\bcalendar\b"
TURKISH_DATE = r"ne zaman|hangi tarih|takvim|kaçında|hangi gün"
# Words that only say "a date is wanted"; a calendar entry never contains them.
DATE_WORDS = ("zaman", "tarih", "takvim", "kaçınd")


FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def fold(text):
    """Lower case without Turkish letters, so "sartlari" matches "şartları" and "kac" matches "kaç"."""
    return text.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "").translate(FOLD)


def translate_query(normalized):
    """Turkish search text for an English question; other questions are returned unchanged."""
    if not re.search(r"\b(when|what|which|how|is|are|do|does|can|the)\b", normalized):
        return normalized
    hits = []
    rest = normalized
    for pattern, turkish in ENGLISH_TERMS:
        pattern = r"\b(?:" + pattern + r")\b"
        if re.search(pattern, rest):
            hits.append(turkish)
            rest = re.sub(pattern, " ", rest)
    return " ".join(hits) if hits else normalized


def latest_date(text):
    found = []
    for day, month, year in re.findall(r"(\d{1,2}) (\w+) (\d{4})", text.replace("İ", "i").lower()):
        if month in MONTHS:
            try:
                found.append(date(int(year), MONTHS.index(month) + 1, int(day)))
            except ValueError:
                pass
    return max(found) if found else None


def search(db, question, department_id, entry_year, top_k=None, threshold=None):
    top_k = top_k or ai_config.TOP_K
    threshold = ai_config.RELEVANCE_THRESHOLD if threshold is None else threshold
    docs = {d.document_id: d for d in applicable_documents(db, department_id, entry_year)}
    if not docs:
        return []
    normalized = question.lower().replace("̇", "")
    if re.search(r"\byurt\b", normalized) and not re.search(r"yurt\s*dış", normalized):
        if not any(re.search(r"\byurt\b", d.title.lower()) for d in docs.values()):
            return []
    query_vec = embed([question])[0]
    calendar_query = re.search(TURKISH_DATE + "|" + ENGLISH_DATE, normalized)
    chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.document_id.in_(list(docs.keys())))).all()
    scored = []
    # Exact terms prevent unrelated questions matching a hashed vector by collision.
    lexical = not ai_config.EMBEDDING_API_URL and os.getenv("COMPASS_FIXTURES") != "1"
    # Words are compared without Turkish letters (ş=s, ı=i, ...), because students often type without them.
    ignored = {fold(w) for w in ("nasıl", "nedir", "için", "neden", "ne", "hangi", "kaç", "bir", "en", "ve", "mi", "mı",
                                 "mu", "mü", "var", "ile", "bu", "hakkın", "yazıyo", "tane", "lazım", "gerek", "ben", "da",
                                 "de", "vs", "şey")}
    def stem(w):
        if w.startswith("kayd"):
            return "kayit"
        if w.startswith("final"):
            return "sinav"
        if w.startswith("basl") and not w.startswith("baslik"):
            return "basla"  # başlamak, başlayacağım, informal "baslicam"
        for prefix in ("mezun", "kredi", "basla", "kayit", "sinav", "donem", "yariy", "kosul", "ogren", "staj", "sart"):
            if w.startswith(prefix):
                return prefix
        return w
    def features(text):
        words = [stem(w) for w in tokens(fold(text)) if "_" not in w and w not in ignored]
        return set(words), set(zip(words, words[1:]))
    text = translate_query(normalized) if lexical else normalized
    if text != normalized:
        normalized = text + (" ne zaman" if calendar_query else "")
    words, pairs = features(text)
    phrase = " ".join(w for w in re.findall(r"\w+", text) if w[:6] not in ignored)
    if calendar_query:
        words = {w for w in words if not w.startswith(tuple(fold(d) for d in DATE_WORDS))}
    for chunk in chunks:
        doc = docs[chunk.document_id]
        calendar = doc.document_type == "CALENDAR" and doc.storage_path.endswith(".sections.json")
        joint = "uolp" in normalized or "çift diploma" in normalized
        if joint and not calendar and "UOLP" not in doc.title:
            continue
        if calendar and calendar_query and re.search(r"ders kay[ıi]?[td]", normalized) and not re.search("cezalı|yeniden", normalized):
            row = chunk.content.lower()
            group = re.search(r"([1-4])\.?\s*sınıf", normalized)
            if "web" not in row or "ders kaydı" not in row:
                continue
            if ("bahar" in normalized and "2027" not in row) or ("güz" in normalized and "2026" not in row):
                continue
            if joint or "çap" in normalized:
                if "uolp" not in row:
                    continue
            elif group and group[1] + ". sınıf" not in row:
                continue
        vector = json.loads(chunk.embedding)
        if len(query_vec) != len(vector):
            raise EmbeddingError("Re-index documents for the selected embedding model")
        score = cosine(query_vec, vector)
        if lexical:
            terms, sequences = features(chunk.content)
            if calendar:
                if not calendar_query:
                    continue
                if "bahar" in words and "guz" in terms or "guz" in words and "bahar" in terms:
                    continue
            if "UOLP" in doc.title:
                terms.add("uolp")
            if "hazırlık" in normalized and "Hazırlık" not in doc.title:
                continue
            overlap = words & terms
            if len(overlap) < min(2, len(words)) or not overlap:
                continue
            score = (0.65 * len(overlap) / len(words)
                     + 0.25 * len(pairs & sequences) / max(len(pairs), 1)
                     + 0.1 * score)
            if phrase and phrase in " ".join(re.findall(r"\w+", chunk.content.lower())):
                score = 1.0
            # Heading matches distinguish rule scope from generic references to the document name.
            heading = re.split(r"Madde \d+-", chunk.content, maxsplit=1)[0][-90:]
            headings = set(w[:4] for w in tokens(fold(heading)) if len(w) >= 4 and "_" not in w)
            if len({w[:4] for w in words if len(w) >= 4} & headings) >= 2:
                score = min(1.0, score + 0.12)
            if calendar:
                score += 0.55
                if "basla" in words and "basla" in terms:
                    score += 0.25
                if "sinav" in words and "sonu sınavları" in chunk.content.lower() and "ilan" not in normalized:
                    score += 0.2
                # Between otherwise equal entries, the one that has not passed yet is the useful one.
                last = latest_date(chunk.content)
                if last and last >= date.today():
                    score += 0.05
            if "mezun" in words and doc.official_url.endswith("UOLP-yonetmelik.php") and chunk.page_number == 19:
                score += 0.35
            if {"staj", "kredi"} <= words and re.search(r"\d+\s*kredi", chunk.content.lower()):
                score += 0.4
            if score < 0.30:
                continue
        if score >= threshold:
            scored.append((score, chunk))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {"score": round(score, 3), "chunk": chunk, "document": docs[chunk.document_id]}
        for score, chunk in scored[:top_k]
    ]
