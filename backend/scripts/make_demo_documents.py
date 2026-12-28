import os
import pymupdf

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "demo_documents")

BANNER = "[Demo sample text written for ITU Compass, not the official document]"

DOCS = {
    "regulation_2021_sample.pdf": [
        "Undergraduate Education Regulation 2021. Article 1. Attendance. Students must attend at least 70 percent of the lectures of a course. A student who does not meet the attendance requirement receives the grade VF.",
        "Article 2. Repeating courses. A student who receives FF or VF in a required course must take the course again. When a course is repeated, the grade of the latest attempt is used in the GPA.",
        "Article 3. Academic probation. A student whose cumulative GPA is below 1.80 at the end of the fourth semester is placed on academic probation. A student on probation may take at most 25 credits in a semester.",
    ],
    "regulation_2023_sample.pdf": [
        "Undergraduate Education Regulation 2023. Article 1. Attendance. Students must attend at least 70 percent of the lectures and 80 percent of the laboratory sessions of a course. A student who does not meet the attendance requirement receives the grade VF.",
        "Article 2. Repeating courses. A student who receives FF or VF in a required course must take the course again in the first semester it is offered. When a course is repeated, the grade of the latest attempt is used in the GPA, even if it is lower.",
        "Article 3. Academic probation. A student whose cumulative GPA is below 2.00 at the end of the fourth semester is placed on academic probation. A student on probation may take at most 20 credits in a semester and must first repeat failed courses.",
        "Article 4. Course load. The normal course load is 30 credits per semester. A student whose cumulative GPA is at least 3.00 may take up to 42 credits with the approval of the academic advisor.",
        "Article 5. Graduation. To graduate, a student must pass all courses of the curriculum, complete the required credits and have a cumulative GPA of at least 2.00. The internship must also be approved.",
    ],
    "calendar_2026_2027_sample.pdf": [
        "Academic Calendar 2026-2027. Fall semester classes start on 21 September 2026. Fall final exams take place from 4 January 2027 to 16 January 2027.",
        "Spring semester course registration is from 2 February 2027 to 6 February 2027. Spring classes start on 9 February 2027. The add and drop week is from 16 February 2027 to 20 February 2027.",
    ],
    "ise_internship_directive_sample.pdf": [
        "Information Systems Engineering Internship Directive. Students must complete an internship of 40 working days in total. The internship can start after the fourth semester is completed.",
        "The internship report must be submitted to the department internship committee within 30 days after the internship ends. Internships abroad are accepted if the company is approved by the committee.",
    ],
    "blg_internship_directive_sample.pdf": [
        "Computer Engineering Internship Directive. Students must complete an internship of 60 working days in two parts. The first part can start after the second year.",
    ],
}


def make(name, pages):
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        rect = pymupdf.Rect(60, 60, page.rect.width - 60, page.rect.height - 60)
        page.insert_textbox(rect, BANNER + "\n\n" + text, fontsize=11)
    doc.save(os.path.join(OUT, name))
    doc.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, pages in DOCS.items():
        make(name, pages)
    print(f"Created {len(DOCS)} demo PDFs in {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
