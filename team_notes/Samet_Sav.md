# Samet Sav: QA & DevOps, Testing & Release Manager

## WBS activities covered
- WBS-10.1 Graduation criteria: `data/curricula/ise_sample_graduation.json` (SAMPLE: 151 credits, 15 technical elective credits, all required courses)
- WBS-11.2 Normalize faculty metadata: `services/faculty_normalize.py`. Normalizes titles (e.g. "Doç. Dr." → "Assoc. Prof. Dr."), research terms, publications and date formats, and requires an official URL.
- WBS-16.1 Integration tests: `tests/test_integration.py` checks that all 38 protected endpoints reject requests without a token, and that the modules agree with each other.
- WBS-16.2 CI and hosting: `.github/workflows/ci.yml` (tests, evaluation, frontend build), `docker-compose.yml`, both Dockerfiles
- WBS-16.3 Acceptance tests: `tests/test_acceptance.py` (new freshman journey, conversation after logout, saving a plan)
- WBS-17.2 User instructions: `docs/USER_GUIDE.md`, `README.md`
- Test setup and demo data: `tests/conftest.py`, `tests/helpers.py`, `scripts/seed_demo.py`

## Commands
- All tests: `cd backend && python -m pytest -q` (175 test runs: 67 integration and acceptance, 43 unit, 56 black box, 9 security)
- Coverage: `python -m pytest -q --cov=app --cov-report=term`
- Load test (server running): `python -m scripts.load_test --all`
- Full instructions: `docs/TESTING.md`
- Demo data: `python -m scripts.seed_demo`
- Docker: `docker compose up --build`

The Docker and CI files have not been run yet. Test them once before the demo.

## Fixed after the code review (25 December 2026)
- Tests updated for the fixes and 10 new tests added (67 in total): health check, citation numbers, citation rows, saved-answer duplicates, widget error, 99 % rule, what-if checks, curriculum editing and credit validation.
- Run `cd backend && python -m pytest -q` before the demo and keep the output; the test numbers on the slides depend on it.

## Added for the Test Specification (25 December 2026)
- `tests/unit/test_units.py`: UNIT-01 to UNIT-39 (pure functions; httpx, the database session and ORM entities are mocked)
- `tests/blackbox/test_blackbox.py`: BB-01 to BB-56 (the pytest parameter ID is the test case ID)
- `tests/additional/test_security.py`: SEC-01 to SEC-09
- `scripts/load_test.py`: PERF-01, PERF-02/03, LOAD-01, STRESS-01 against a running server
- `pytest-cov` added to `requirements.txt`; CI prints the coverage
- These files were written without running them on a machine with all requirements installed. Run the commands in `docs/TESTING.md` once, fix anything that fails, and keep the output files: Section 4 of the Test Specification is filled only from that run.
