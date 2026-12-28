import json
import re

MAX_RESULTS = 10

STOP = {
    "and", "or", "the", "of", "in", "on", "for", "to", "a", "an", "with", "using", "based", "systems", "system",
    "study", "analysis", "approach", "i", "am", "interested", "want", "my", "thesis", "about", "topic", "research",
}


def terms(text):
    words = re.findall(r"[a-zçğıöşü0-9]+", text.lower())
    return {w for w in words if w not in STOP and len(w) > 2}


def profile_terms(profile):
    areas = json.loads(profile.research_areas)
    pubs = json.loads(profile.publications)
    text = " ".join(areas) + " " + " ".join(p["title"] for p in pubs)
    return terms(text), areas, pubs


def match_faculty(profiles, query):
    query_terms = terms(query)
    results = []
    for p in profiles:
        p_terms, areas, pubs = profile_terms(p)
        shared = query_terms & p_terms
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
            "official_url": p.official_url,
            "last_verified_at": p.last_verified_at.isoformat(),
        })
    results.sort(key=lambda r: (-r["score"], r["name"]))
    return results[:MAX_RESULTS]
