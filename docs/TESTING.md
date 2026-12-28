# Testing ITU Compass

This file explains how to run the tests of the Test Specification and which output to keep.

## Test files

| Test group | IDs | File |
|---|---|---|
| Unit tests | UNIT-01 to UNIT-39 | `backend/tests/unit/test_units.py` |
| Integration and acceptance tests | IT-01 to IT-67 | `backend/tests/test_*.py` |
| Black box tests | BB-01 to BB-56 | `backend/tests/blackbox/test_blackbox.py` |
| Security tests | SEC-01 to SEC-09 | `backend/tests/additional/test_security.py` |
| Performance, load and stress tests | PERF-01 to PERF-03, LOAD-01, STRESS-01 | `backend/scripts/load_test.py` |
| Retrieval evaluation | 15 answerable and 5 out-of-scope questions | `backend/eval/evaluate.py` |

Unit test functions start with their ID (`test_unit_07_...`). Black box cases use the ID as the pytest parameter (`test_register[BB-07]`), or have it in the function name (`test_bb_11_...`). The mapping of IT IDs to test functions is in Section 2.1 of the Test Specification.

## 1. Automated tests with coverage

```bash
cd backend
pip install -r requirements.txt
python -m pytest -v --junitxml=test-results.xml --cov=app --cov-report=term > pytest-output.txt
```

The tests create their own temporary SQLite database and storage folder, load the demo data and delete everything at the end. No LLM or embedding service is needed: the AI calls are mocked in the unit tests, and the other tests use the local embeddings and extractive answers.

Keep `pytest-output.txt` (pass/fail of every test and the coverage table) and `test-results.xml` (the time of each test).

## 2. Performance, load and stress tests

```bash
cd backend
python -m scripts.seed_demo  # use an isolated empty database
python -m scripts.import_official
python -m scripts.seed_load
uvicorn app.main:app --port 8000                        # leave this running
# in a second terminal:
python -m scripts.load_test --all --out load-results.json > load-output.txt
```

`--all` runs PERF-01 (1 user), PERF-02 (20 questions, service fallback without a model), LOAD-01 (10 users) and STRESS-01 (50 users). For PERF-03 start the server with `LLM_API_URL`, `LLM_API_KEY`, `EMBEDDING_API_URL` and `EMBEDDING_API_KEY` set and run `python -m scripts.load_test --chat --llm`.

Write down the machine (CPU, RAM, operating system) and the database used, because the latency depends on them.

## 3. Retrieval evaluation

```bash
cd backend
python -m scripts.seed_demo && python -m scripts.import_official && python eval/evaluate.py > eval-output.txt
```

## What to keep for the report

Section 4 of the Test Specification reports only results that were observed. Keep these files from the run that is reported, and write down the date and the name of the person who ran the tests:

- `pytest-output.txt` and `test-results.xml`
- `load-output.txt` and `load-results.json`
- `eval-output.txt`

Tests that were not executed (for example the usability test UAT-01 before it is held) are reported as **Not run**.
