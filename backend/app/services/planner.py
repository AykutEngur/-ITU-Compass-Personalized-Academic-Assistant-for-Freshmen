from app.services.prerequisites import build_graph, check_eligibility


def course_guidance(courses, rules, grades):
    graph = build_graph([c.course_code for c in courses], rules)
    eligible = {}
    blocked = []
    for course in sorted(courses, key=lambda c: ((c.semester or 99), c.course_code)):
        result = check_eligibility(graph, course.course_code, grades)
        if result["already_passed"]:
            continue
        item = {
            "course_code": course.course_code,
            "name": course.name,
            "credits": course.credits,
            "category": course.category,
            "semester": course.semester,
        }
        if result["eligible"]:
            prereqs = [f"{p} (min {graph.edges[p, course.course_code]['min_grade']})" for p in graph.predecessors(course.course_code)]
            item["reason"] = "Prerequisites met: " + ", ".join(prereqs) if prereqs else "No prerequisites"
            if course.course_code in grades:
                item["reason"] += " · retake"
            eligible.setdefault(course.category, []).append(item)
        else:
            item["missing"] = result["unmet_prerequisites"]
            blocked.append(item)
    return {"eligible": eligible, "blocked": blocked}


def eligibility_for(courses, rules, grades, course_code):
    graph = build_graph([c.course_code for c in courses], rules)
    if course_code not in graph:
        return None
    return check_eligibility(graph, course_code, grades)
