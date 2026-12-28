import re

GRADE_POINTS = {"BA+": 3.75, "BB+": 3.25, "CB+": 2.75, "CC+": 2.25, "DC+": 1.75, "DD+": 1.25, "AA": 4.0, "BA": 3.5, "BB": 3.0, "CB": 2.5, "CC": 2.0, "DC": 1.5, "DD": 1.0, "FF": 0.0, "VF": 0.0}
FAILING = {"FF", "VF"}
SEASONS = {"Spring": 0, "Summer": 1, "Fall": 2}


def is_valid_grade(grade):
    return grade in GRADE_POINTS


def is_passing(grade):
    return grade == "BL" or (grade in GRADE_POINTS and grade not in FAILING)


def grade_at_least(grade, min_grade):
    if grade not in GRADE_POINTS or not is_passing(grade):
        return False
    return GRADE_POINTS[grade] >= GRADE_POINTS[min_grade]


def parse_semester(semester):
    match = re.fullmatch(r"(\d{4}) (Fall|Spring|Summer)", semester or "")
    if not match:
        return None
    return int(match.group(1)), match.group(2)


def semester_key(semester):
    parsed = parse_semester(semester)
    if parsed is None:
        return -1
    year, season = parsed
    return year * 3 + SEASONS[season]


def latest_attempts(records):
    latest = {}
    for code, semester, grade in records:
        if code not in latest or semester_key(semester) >= semester_key(latest[code][0]):
            latest[code] = (semester, grade)
    return {code: grade for code, (semester, grade) in latest.items()}
