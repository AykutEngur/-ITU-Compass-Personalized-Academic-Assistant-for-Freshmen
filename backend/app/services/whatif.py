from app.services.grades import is_valid_grade, is_passing
from app.services.planner import course_guidance
from app.services.graduation import graduation_progress


class ScenarioError(Exception):
    pass


def apply_changes(grades, changes, course_codes):
    new_grades = dict(grades)
    for change in changes:
        code = change.get("course_code")
        outcome = change.get("outcome")
        if code not in course_codes:
            raise ScenarioError(f"{code} is not in your curriculum")
        if outcome == "PASS":
            grade = change.get("grade") or "CC"
            if is_valid_grade(grade) and not is_passing(grade):
                raise ScenarioError(f"A passed course needs a passing grade (AA ... DD), not {grade}")
        elif outcome == "FAIL":
            grade = "FF"
        elif outcome == "RETAKE":
            grade = change.get("grade")
            if not grade:
                raise ScenarioError(f"Choose the grade you expect in the retake of {code}")
        else:
            raise ScenarioError(f"Unknown outcome {outcome}")
        if not is_valid_grade(grade):
            raise ScenarioError(f"{grade} is not on the ITU grade scale")
        new_grades[code] = grade
    return new_grades


def run_scenario(courses, rules, requirements, grades, changes):
    codes = {c.course_code for c in courses}
    new_grades = apply_changes(grades, changes, codes)
    for course in courses:
        if course.category == "NONCREDIT" and any(c["course_code"] == course.course_code for c in changes):
            new_grades[course.course_code] = "BL" if is_passing(new_grades[course.course_code]) else "BZ"

    before_guidance = course_guidance(courses, rules, grades)
    after_guidance = course_guidance(courses, rules, new_grades)
    before_progress = graduation_progress(courses, requirements, grades)
    after_progress = graduation_progress(courses, requirements, new_grades)

    def eligible_codes(guidance):
        return {item["course_code"] for items in guidance["eligible"].values() for item in items}

    before_set = eligible_codes(before_guidance)
    after_set = eligible_codes(after_guidance)
    now_passed = {code for code, grade in new_grades.items() if is_passing(grade)}
    newly = sorted(after_set - before_set)
    lost = sorted(before_set - after_set - now_passed)
    passed = sorted((before_set - after_set) & now_passed)
    no_change = (not newly and not lost and not passed
                 and before_progress["earned_credits"] == after_progress["earned_credits"]
                 and before_progress["completion_percent"] == after_progress["completion_percent"])

    return {
        "hypothetical": True,
        "changes": changes,
        "no_change": no_change,  # UC-07 A3
        "newly_eligible": newly,
        "no_longer_eligible": lost,
        "passed_in_scenario": passed,
        "guidance": after_guidance,
        "progress_before": before_progress["completion_percent"],
        "progress_after": after_progress["completion_percent"],
        "credits_before": before_progress["earned_credits"],
        "credits_after": after_progress["earned_credits"],
    }
