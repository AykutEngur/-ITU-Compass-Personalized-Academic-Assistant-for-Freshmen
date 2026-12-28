# Yeşim Gündoğdu: Academic Rules & Graduation Planner

## WBS activities covered
- WBS-8.1 Model supported curriculum: `services/curriculum.py` validates and saves a version. It checks the department, the entry-year range overlap with other versions, duplicate courses, unknown course references and grades.
- WBS-8.2 Prerequisite rule graph: `services/prerequisites.py` (NetworkX). Cycles are rejected with the courses named.
- WBS-9.1 Course guidance: `services/planner.py`. Eligible courses grouped by category with the reason; blocked courses with missing prerequisites.
- WBS-9.2 What-if scenarios: `services/whatif.py`. Results are labelled hypothetical and never change stored records.
- WBS-10.2 Completion gaps: `services/graduation.py`. Earned vs required credits, remaining required courses, elective groups, percentage.
- `services/grades.py`: ITU grade scale, FF/VF not passed, latest attempt by semester.
- `data/curricula/ise_sample_curriculum.json`: SAMPLE ISE curriculum (29 courses, 23 prerequisite rules). Replace with official data.

## Endpoints
`/api/planner/courses`, `/api/planner/eligibility/{course_code}`, `/api/planner/guidance`, `/api/planner/what-if`, `/api/graduation`

## Tests
`cd backend && python -m pytest -q tests/test_planner.py`
Covers positive, negative and boundary eligibility (ISE 401 needs ISE 304 with CC: DC fails, CC passes), guidance lists, graduation values for Can, what-if not changing data, and cycle, unknown-course and overlap rejection.

## Fixed after the code review (25 December 2026)
- Graduation progress shows at most 99 % while a required course or elective group is missing, and 100 % with a notice only when all modelled requirements are met (FR-15, UC-08 A1). Without graduation requirements the tracker returns "cannot be calculated" (409) instead of 0 % (UC-08 E1).
- What-if: `no_change` flag (UC-07 A3), a retake needs a grade, and "pass" with FF is rejected.
- Curriculum validation: credits must be greater than 0, total-credit and elective-group requirements need credits, and an elective group needs its category. New `update_curriculum` and `export_curriculum` for editing a version in place; a course with student records cannot be removed.
