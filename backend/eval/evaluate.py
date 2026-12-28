import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Department
from app.services.retrieval import search

HERE = os.path.dirname(__file__)


def main():
    with open(os.path.join(HERE, "questions.json"), encoding="utf-8") as f:
        data = json.load(f)
    db = SessionLocal()
    dept = db.scalar(select(Department).where(Department.code == data["department_code"]))

    hits = 0
    answerable = 0
    refused_ok = 0
    out_of_scope = 0
    wrong_department = 0

    for q in data["questions"]:
        results = search(db, q["question"], dept.department_id, data["entry_year"])
        for r in results:
            doc = r["document"]
            if doc.applicability_scope == "DEPARTMENT" and dept.code not in [d.department.code for d in doc.departments]:
                wrong_department += 1
        if q["expected_title"] is None:
            out_of_scope += 1
            ok = len(results) == 0
            refused_ok += ok
            print(("OK  " if ok else "FAIL"), "[out of scope]", q["question"], "->", "no passage" if ok else results[0]["document"].title)
            continue
        answerable += 1
        top = results[0] if results else None
        ok = top is not None and top["document"].title == q["expected_title"] and top["chunk"].page_number == q["expected_page"]
        hits += ok
        got = f"{top['document'].title} p.{top['chunk'].page_number} ({top['score']})" if top else "no passage"
        print(("OK  " if ok else "FAIL"), q["question"], "->", got)

    print()
    print(f"Top-1 retrieval accuracy: {hits}/{answerable}")
    print(f"Out-of-scope questions refused: {refused_ok}/{out_of_scope}")
    print(f"Passages from another department: {wrong_department}")
    db.close()
    return hits == answerable and refused_ok == out_of_scope and wrong_department == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
