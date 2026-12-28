from app.services.grades import is_passing

ALL_MET = "All modelled graduation requirements are met. Graduation is approved only by the university."


def graduation_progress(courses, requirements, grades):
    by_code = {c.course_code: c for c in courses}
    passed = [code for code, grade in grades.items() if is_passing(grade) and code in by_code]
    earned = sum(by_code[code].credits for code in passed)

    total_required = 0
    required_done = []
    required_left = []
    groups = []

    for req in requirements:
        if req.requirement_type == "TOTAL_CREDITS":
            total_required = req.required_credits or 0
        elif req.requirement_type == "REQUIRED_COURSE" and req.course:
            item = {"course_code": req.course.course_code, "name": req.course.name, "credits": req.course.credits}
            if req.course.course_code in passed:
                required_done.append(item)
            else:
                required_left.append(item)
        elif req.requirement_type == "ELECTIVE_GROUP":
            group_passed = [code for code in passed if by_code[code].category == req.category]
            group_credits = sum(by_code[code].credits for code in group_passed)
            needed = req.required_credits or 0
            earned -= max(0, group_credits - needed)
            groups.append({
                "category": req.category,
                "description": req.description,
                "required_credits": needed,
                "earned_credits": group_credits,
                "remaining_credits": max(0, needed - group_credits),
                "passed_courses": group_passed,
            })

    defined = len(requirements) > 0
    groups_left = any(g["remaining_credits"] > 0 for g in groups)
    credits_short = bool(total_required) and earned < total_required
    all_met = defined and not required_left and not groups_left and not credits_short

    if not defined:
        percent = None  # UC-08 E1: progress cannot be calculated without graduation requirements
    elif total_required:
        percent = round(min(earned, total_required) * 100 / total_required)
    else:
        items = len(required_done) + len(required_left) + len(groups)
        done = len(required_done) + sum(1 for g in groups if g["remaining_credits"] == 0)
        percent = round(done * 100 / items) if items else 0
    if percent is not None:
        # Enough credits but a required course or elective group still missing must not show 100 %.
        percent = 100 if all_met else min(percent, 99)

    return {
        "earned_credits": earned,
        "required_credits": total_required,
        "completion_percent": percent,
        "all_requirements_met": all_met,
        "requirements_defined": defined,
        "notice": ALL_MET if all_met else None,
        "required_completed": required_done,
        "required_remaining": required_left,
        "elective_groups": groups,
    }
