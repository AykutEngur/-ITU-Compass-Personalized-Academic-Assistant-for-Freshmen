import json
import re

MAX_RESULTS = 10

STOP = {
    "and", "or", "the", "of", "in", "on", "for", "to", "a", "an", "with", "using", "based", "systems", "system",
    "study", "analysis", "approach", "i", "am", "interested", "want", "my", "thesis", "about", "topic", "research",
}


def terms(text):
    words = re.findall(r"[a-zçğıöşü0-9]+", fold(text))
    return {w for w in words if w not in STOP and len(w) > 2}


# The department pages are Turkish or English; a topic typed in one language has to find the other.
GLOSSARY = [
    ("physics", "fizik"), ("robotics", "robotik"), ("energy", "enerji"), ("artificial intelligence", "yapay zeka"),
    ("machine learning", "makina öğrenmesi"), ("deep learning", "derin öğrenme"), ("optimization", "optimizasyon"),
    ("materials", "malzeme"), ("composite", "kompozit"), ("nanotechnology", "nanoteknoloji"),
    ("fluid mechanics", "akışkanlar mekaniği"), ("thermodynamics", "termodinamik"), ("heat transfer", "ısı transferi"),
    ("manufacturing", "imalat"), ("additive", "eklemeli"), ("vibration", "titreşim"), ("acoustics", "akustik"),
    ("control", "kontrol"), ("mechatronics", "mekatronik"), ("biomechanics", "biyomekanik"),
    ("vehicle", "taşıt"), ("autonomous", "otonom"), ("combustion", "yanma"), ("engines", "motorlar"),
    ("hydrogen", "hidrojen"), ("renewable", "yenilenebilir"), ("aerodynamics", "aerodinamik"),
    ("quantum", "kuantum"), ("cosmology", "kozmoloji"), ("astrophysics", "astrofizik"), ("particle", "parçacık"),
    ("optics", "optik"), ("laser", "lazer"), ("gravity", "gravitasyon"), ("condensed matter", "yoğun madde"),
    ("statistics", "istatistik"), ("mathematics", "matematik"), ("geometry", "geometri"), ("data", "veri"),
    ("sensors", "sensör"), ("design", "tasarım"),
]
# Asking for a whole field should list that department even when no area repeats the field's name.
DEPARTMENT_TERMS = {
    "FIZ": "physics fizik", "MAT": "mathematics matematik", "MAK": "mechanical",
}


def fold(text):
    return text.replace("İ", "i").lower().replace("makine öğren", "makina öğren")


def expand(query):
    text = fold(query)
    extra = []
    for english, turkish in GLOSSARY:
        if re.search(r"\b" + english, text):
            extra.append(turkish)
        if re.search(r"\b" + turkish, text):
            extra.append(english)
    return " ".join([text] + extra)


def profile_terms(profile):
    areas = json.loads(profile.research_areas)
    pubs = json.loads(profile.publications)
    text = " ".join(areas) + " " + " ".join(p["title"] for p in pubs)
    return terms(text), areas, pubs


def match_faculty(profiles, query):
    query_terms = terms(expand(query))
    results = []
    for p in profiles:
        p_terms, areas, pubs = profile_terms(p)
        field = terms(DEPARTMENT_TERMS.get(p.department.code, ""))
        shared = query_terms & (p_terms | field)
        if not shared:
            continue
        matched_areas = [a for a in areas if terms(a) & shared]
        related = [pub for pub in pubs if terms(pub["title"]) & shared]
        results.append({
            "faculty_id": p.faculty_id,
            "name": p.name,
            "title": p.title,
            "department_code": p.department.code,
            "score": len(shared),
            "shared_terms": sorted(shared),
            "matched_areas": matched_areas,
            "related_work": (related or pubs)[:3],
            "areas": areas[:6],
            "official_url": p.official_url,
            "last_verified_at": p.last_verified_at.isoformat(),
        })
    results.sort(key=lambda r: (-r["score"], not r["related_work"], r["name"]))
    return results[:MAX_RESULTS]
