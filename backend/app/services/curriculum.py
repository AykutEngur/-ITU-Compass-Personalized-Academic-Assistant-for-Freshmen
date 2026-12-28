from sqlalchemy import select

from app.models import Department, CurriculumVersion
from app.models_academic import Course, PrerequisiteRule, GraduationRequirement, CompletedCourse
from app.services.grades import is_valid_grade, latest_attempts
from app.services.prerequisites import build_graph, find_cycle


class CurriculumError(Exception):
    pass


class CurriculumNotFound(Exception):
    pass


def ranges_overlap(a_from, a_to, b_from, b_to):
    a_end = a_to if a_to is not None else 9999
    b_end = b_to if b_to is not None else 9999
    return a_from <= b_end and b_from <= a_end


def validate_curriculum(db, data, existing=None):
    department = db.scalar(select(Department).where(Department.code == data.get("department_code")))
    if department is None:
        raise CurriculumError(f"Unknown department {data.get('department_code')}")

    year_from = data.get("entry_year_from")
    year_to = data.get("entry_year_to")
    if not isinstance(year_from, int) or (year_to is not None and year_to < year_from):
        raise CurriculumError("Entry year range is not valid")

    if existing is not None and (existing.department_id != department.department_id
                                 or existing.entry_year_from != year_from or existing.entry_year_to != year_to):
        raise CurriculumError("The department and entry years of an existing version cannot be changed. Create a new version instead.")

    others = db.scalars(select(CurriculumVersion).where(CurriculumVersion.department_id == department.department_id)).all()
    for other in others:
        if existing is not None and other.curriculum_version_id == existing.curriculum_version_id:
            continue
        if ranges_overlap(year_from, year_to, other.entry_year_from, other.entry_year_to):
            other_to = other.entry_year_to if other.entry_year_to else ""
            raise CurriculumError(
                f"Entry years overlap with version {other.curriculum_version_id} "
                f"({department.code} {other.entry_year_from}-{other_to})"
            )

    courses = data.get("courses") or []
    if not courses:
        raise CurriculumError("A curriculum version needs at least one course")
    codes = set()
    for course in courses:
        code = course.get("course_code")
        if not code or not course.get("name") or not isinstance(course.get("credits"), int):
            raise CurriculumError(f"Course {code or '?'} is missing code, name or credits")
        noncredit = course.get("category") == "NONCREDIT"
        if noncredit and course["credits"] != 0:
            raise CurriculumError(f"Non-credit course {code} must carry zero credits")
        if course["credits"] <= 0 and not noncredit:
            raise CurriculumError(f"Course {code} must have more than 0 credits")
        if code in codes:
            raise CurriculumError(f"Course {code} appears twice")
        codes.add(code)

    rules = []
    for rule in data.get("prerequisites") or []:
        course_code = rule.get("course_code")
        required = rule.get("requires")
        min_grade = rule.get("min_grade", "DD")
        if course_code not in codes or required not in codes:
            raise CurriculumError(f"Prerequisite {required} -> {course_code} refers to a course that is not in this curriculum")
        if not is_valid_grade(min_grade):
            raise CurriculumError(f"Minimum grade {min_grade} is not on the ITU grade scale")
        rules.append((course_code, required, min_grade))

    cycle = find_cycle(build_graph(codes, rules))
    if cycle:
        raise CurriculumError("Prerequisite cycle between " + ", ".join(cycle))

    for req in data.get("graduation_requirements") or []:
        kind = req.get("requirement_type")
        if kind not in ("TOTAL_CREDITS", "REQUIRED_COURSE", "ELECTIVE_GROUP"):
            raise CurriculumError(f"Unknown requirement type {kind}")
        if kind == "REQUIRED_COURSE" and req.get("course_code") not in codes:
            raise CurriculumError(f"Required course {req.get('course_code')} is not in this curriculum")
        if kind in ("TOTAL_CREDITS", "ELECTIVE_GROUP"):
            credits = req.get("required_credits")
            if not isinstance(credits, int) or credits <= 0:
                raise CurriculumError(f"{kind} needs required_credits greater than 0")
        if kind == "ELECTIVE_GROUP" and not req.get("category"):
            raise CurriculumError("ELECTIVE_GROUP needs the category of its courses")

    return department, rules


def save_curriculum(db, data):
    department, rules = validate_curriculum(db, data)
    version = CurriculumVersion(
        department_id=department.department_id,
        entry_year_from=data["entry_year_from"],
        entry_year_to=data.get("entry_year_to"),
        is_validated=True,
    )
    db.add(version)
    db.flush()

    by_code = {}
    for c in data["courses"]:
        course = Course(
            curriculum_version_id=version.curriculum_version_id,
            course_code=c["course_code"],
            name=c["name"],
            credits=c["credits"],
            category=c.get("category", "REQUIRED"),
            semester=c.get("semester"),
        )
        db.add(course)
        by_code[c["course_code"]] = course
    db.flush()
    add_rules_and_requirements(db, version, by_code, rules, data)
    db.commit()
    return version


def add_rules_and_requirements(db, version, by_code, rules, data):
    for course_code, required, min_grade in rules:
        db.add(PrerequisiteRule(
            course_id=by_code[course_code].course_id,
            required_course_id=by_code[required].course_id,
            min_grade=min_grade,
        ))
    for req in data.get("graduation_requirements") or []:
        course = by_code.get(req.get("course_code"))
        db.add(GraduationRequirement(
            curriculum_version_id=version.curriculum_version_id,
            requirement_type=req["requirement_type"],
            category=req.get("category"),
            required_credits=req.get("required_credits"),
            required_count=req.get("required_count"),
            course_id=course.course_id if course else None,
            description=req.get("description"),
        ))


def update_curriculum(db, version_id, data):
    """UC-12 main flow: change the courses, rules and requirements of an existing version in place.

    Course rows are kept (matched by code) so that completed-course records stay valid.
    """
    version = db.get(CurriculumVersion, version_id)
    if version is None:
        raise CurriculumNotFound()
    department, rules = validate_curriculum(db, data, existing=version)

    existing = {c.course_code: c for c in db.scalars(select(Course).where(Course.curriculum_version_id == version_id)).all()}
    new_codes = {c["course_code"] for c in data["courses"]}
    removed = [c for code, c in existing.items() if code not in new_codes]
    for course in removed:
        if db.scalar(select(CompletedCourse).where(CompletedCourse.course_id == course.course_id).limit(1)) is not None:
            raise CurriculumError(f"Course {course.course_code} cannot be removed because students have completed-course records for it")

    course_ids = [c.course_id for c in existing.values()]
    if course_ids:
        for rule in db.scalars(select(PrerequisiteRule).where(PrerequisiteRule.course_id.in_(course_ids))).all():
            db.delete(rule)
    for req in db.scalars(select(GraduationRequirement).where(GraduationRequirement.curriculum_version_id == version_id)).all():
        db.delete(req)
    db.flush()
    for course in removed:
        db.delete(course)
    db.flush()

    by_code = {}
    for c in data["courses"]:
        course = existing.get(c["course_code"])
        if course is None:
            course = Course(curriculum_version_id=version_id, course_code=c["course_code"])
            db.add(course)
        course.name = c["name"]
        course.credits = c["credits"]
        course.category = c.get("category", "REQUIRED")
        course.semester = c.get("semester")
        by_code[c["course_code"]] = course
    db.flush()
    add_rules_and_requirements(db, version, by_code, rules, data)
    db.commit()
    return version


def export_curriculum(db, version_id):
    """The version in the same JSON format that the admin panel sends, so it can be edited and saved again."""
    version = db.get(CurriculumVersion, version_id)
    if version is None:
        raise CurriculumNotFound()
    courses, rules, requirements = load_version(db, version_id)
    return {
        "curriculum_version_id": version.curriculum_version_id,
        "department_code": version.department.code,
        "entry_year_from": version.entry_year_from,
        "entry_year_to": version.entry_year_to,
        "courses": [
            {"course_code": c.course_code, "name": c.name, "credits": c.credits, "category": c.category, "semester": c.semester}
            for c in sorted(courses, key=lambda c: ((c.semester or 99), c.course_code))
        ],
        "prerequisites": [{"course_code": a, "requires": b, "min_grade": g} for a, b, g in rules],
        "graduation_requirements": [
            {key: value for key, value in {
                "requirement_type": r.requirement_type, "category": r.category, "required_credits": r.required_credits,
                "required_count": r.required_count, "course_code": r.course.course_code if r.course else None,
                "description": r.description,
            }.items() if value is not None}
            for r in requirements
        ],
    }


def load_version(db, version_id):
    courses = db.scalars(select(Course).where(Course.curriculum_version_id == version_id)).all()
    course_ids = [c.course_id for c in courses]
    rules = db.scalars(select(PrerequisiteRule).where(PrerequisiteRule.course_id.in_(course_ids))).all()
    requirements = db.scalars(select(GraduationRequirement).where(GraduationRequirement.curriculum_version_id == version_id)).all()
    rule_tuples = [(r.course.course_code, r.required_course.course_code, r.min_grade) for r in rules]
    return courses, rule_tuples, requirements


def student_grades(db, profile):
    rows = db.scalars(select(CompletedCourse).join(Course).where(CompletedCourse.profile_id == profile.profile_id, Course.curriculum_version_id == profile.curriculum_version_id)).all()
    return latest_attempts([(r.course.course_code, r.semester, r.letter_grade) for r in rows])
