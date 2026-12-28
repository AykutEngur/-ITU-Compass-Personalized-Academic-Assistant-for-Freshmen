import networkx as nx

from app.services.grades import grade_at_least, is_passing


def build_graph(courses, rules):
    graph = nx.DiGraph()
    for code in courses:
        graph.add_node(code)
    for course_code, required_code, min_grade in rules:
        graph.add_edge(required_code, course_code, min_grade=min_grade)
    return graph


def find_cycle(graph):
    try:
        cycle = nx.find_cycle(graph)
        return [edge[0] for edge in cycle]
    except nx.NetworkXNoCycle:
        return None


def unmet_prerequisites(graph, course_code, grades):
    missing = []
    for required_code in graph.predecessors(course_code):
        min_grade = graph.edges[required_code, course_code]["min_grade"]
        current = grades.get(required_code)
        if current is None or not grade_at_least(current, min_grade):
            missing.append({"course_code": required_code, "min_grade": min_grade, "current_grade": current})
    return missing


def check_eligibility(graph, course_code, grades):
    passed = course_code in grades and is_passing(grades[course_code])
    missing = unmet_prerequisites(graph, course_code, grades)
    return {
        "course_code": course_code,
        "already_passed": passed,
        "eligible": not passed and len(missing) == 0,
        "satisfied": [
            f"{p} (min {graph.edges[p, course_code]['min_grade']}, earned {grades[p]})"
            for p in graph.predecessors(course_code)
            if p in grades and grade_at_least(grades[p], graph.edges[p, course_code]["min_grade"])
        ],
        "unmet_prerequisites": missing,
    }
