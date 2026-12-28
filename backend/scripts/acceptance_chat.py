"""Measure generated answers on an isolated seeded demo. No credentials are logged."""
import json
import os
from pathlib import Path
from time import monotonic
import httpx

def run():
    questions = json.loads((Path(__file__).parents[1]/"eval/questions.json").read_text())["questions"]
    with httpx.Client(base_url=os.getenv("BASE_URL","http://127.0.0.1:8101"),timeout=60) as client:
        session = client.post("/api/auth/login",json={"email":"can@demo.itucompass.dev","password":"Demo12345"})
        client.headers["Authorization"]="Bearer "+session.raise_for_status().json()["access_token"]
        times=[]
        correct=0
        for q in questions:
            start=monotonic()
            reply=client.post("/api/assistant/ask", json={"question":q["question"]}).raise_for_status().json()["reply"]
            times.append(round(monotonic()-start,3))
            pages=[p for c in reply["citations"] if c["title"]==q["expected_title"] for p in c["pages"]]
            status=reply["evidence_status"]
            ok=(status=="SUPPORTED" and q["expected_page"] in pages) if q["expected_page"] else status=="INSUFFICIENT"
            correct+=ok
            print(json.dumps(dict(question=q["question"],seconds=times[-1],status=status,pages=pages,match=ok,answer=reply["content"]),ensure_ascii=False),flush=True)
        print(json.dumps(dict(matches=correct,total=len(times),p90_seconds=sorted(times)[17])))

if __name__=="__main__":
    run()
