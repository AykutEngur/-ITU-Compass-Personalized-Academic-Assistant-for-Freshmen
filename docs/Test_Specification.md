# ITU Compass · Test Specification

ISE304 Software Engineering · ITU Compass Group · 29 December 2026 · v1.0

Change log · Initial local execution against the working tree based on b25de85. The project roster is in [README](../README.md).

## 1. Introduction

This report covers FR-01 through FR-22 and NFR-01 through NFR-17. A passing fixture checks the coded behavior under its stated conditions. Hosted performance, source accuracy and human acceptance have separate gates.

## 2. Test plan

### 2.1 Strategy and 2.2 subjects

Run [backend tests](../backend/tests/) with a temporary database, followed by a fresh PostgreSQL migration and official source import. Build the Next.js client and exercise it with a separate seeded backend. Commands are in [TESTING](TESTING.md) and [CI](../.github/workflows/ci.yml). For each use case compare the result, persisted state and access restrictions.

| Use cases | Components | Test modules under backend/tests | Expected outcome |
|---|---|---|---|
| UC-01–02 | CMP-01–03 | test_auth, test_access, additional/test_security | Student registration, generic denials, enforced expiry and role |
| UC-03 | CMP-04,10 | test_profile, test_completed_courses | Supported records persist and latest attempts win |
| UC-04–05 | CMP-05,06 | test_assistant, test_specification | Evidence, refusal, owner-bound history or service notice |
| UC-06–08 | CMP-07 | test_planner, test_specification | Eligibility, unchanged hypothetical profile and exact progress |
| UC-09 | CMP-08 | test_matching | Ranked explanations or no result |
| UC-10 | CMP-09 | test_dashboard, test_specification | Owned bookmarks, upcoming events, widget isolation |
| UC-11–12 | CMP-05,11 | test_documents, test_planner, test_specification | Valid changes persist and invalid inputs are rejected |

### 2.3 Black box

The [56 executable cases](../backend/tests/blackbox/test_blackbox.py) give each request, input partition, expected status and field. Registration covers valid, malformed, duplicate and disallowed role inputs. Academic records cover known and unknown courses, valid and invalid semesters, and passing and failing marks. Chat partitions include blank, three-character, 1,001-character and unsupported questions. Document cases distinguish invalid metadata, invalid format and successful processing. Student sessions use unique test identities.

### 2.4 White box

[UNIT-01–39](../backend/tests/unit/test_units.py) cover token checks, grade boundaries, graph reachability, PDF extraction, chunking, vectors, version changes, citations and ranking. Mock HTTP responses isolate provider errors and rate limits. [Ten rule checks](../backend/tests/test_specification.py) exercise five eligibility outcomes, three grade changes and two independent transcript totals. The reference student earns 97 credits and displays 64%. [Frontend tests](../frontend/tests/links.test.mjs) check destination IDs, allowed hosts and page fragments.

## 3. Additional tests

1. SEC-01–09 plus owner checks cover access boundaries. The health fault test simulates a connection error and expects HTTP 503.
2. Measure p95 for 10 distinct demo users doing 10 rounds of 7 routine reads. Target ≤2 seconds. For chat, measure p90 ≤15 seconds with the real service available. A service-error response fails the live-service run.
3. Run separate stress tests only against an isolated demo. Record errors and latency at 50 sessions.
4. UAT-01 requires five students to save a profile, ask an academic question and prepare a course plan without assistance. Record a pass only when all three tasks succeed unaided. At least four students must pass. Use [review records](evidence/review.csv). For UAT-03 check each answer against the actual PDF page or explicit refusal. For UAT-04 judge topic relevance, publication and non-availability notice. UAT-02 is the browser, keyboard and real-phone walkthrough, UAT-05 the timed demo rehearsal and UAT-06 the independent setup; the IDs match the formal Test Specification.

## 4. Observed results

| Test | Result | Scope |
|---|---|---|
| Backend | [196 passed, 94% statement coverage](evidence/coverage.txt); 199 passed in CI run #19 after three flow tests were added (`tests/test_flows.py`) | Python 3.12, SQLite. Six dependency warnings. |
| Frontend | 6 passed, production build succeeded | Node 22, Next.js 15.5.31 |
| Browser | [12 student flows and 1 axe audit passed](evidence/release-browser.txt) | Chromium, Firefox and WebKit at 375, 768 and 1440 px. Chromium checked nine routes and all four admin tabs with axe. Each engine opened both US sequences at 375 px and verified zero initial credits. Other engines skipped the duplicate axe job. The two duplicate axe jobs are excluded from the pass count. |
| Database | Passed | Local PostgreSQL, migrations applied twice, official import and health check. Connection loss simulated in pytest. |
| Retrieval | [15/15 expected pages, 5/5 out-of-scope refusals](evidence/retrieval.txt) | Internship questions against the expanded index. Separate local model checks matched fall finals, two registration windows and UOLP Article 19. See the local model run below. |
| Matching | 5/5 expected first results, unrelated input empty | [Topic definitions](../backend/scripts/evaluate_faculty.py), four real profiles. Human relevance review pending. |
| Local load | [700 successful reads, p95 56.4 ms](evidence/load.json) | SQLite, 10 separate accounts. Hosted test pending. |
| Local chat | [20 local model requests, p90 0.798 s](evidence/local-llm.json) | Ollama Llama 3.1 8B selected verbatim evidence. All 15 expected pages and 5 refusals matched. This does not measure semantic correctness or hosted latency. |
| Cloud checks (LIVE-01, LIVE-02) | Security and CORS passed; routine reads 72–232 ms; 10 parallel sessions p95 2033 ms | Render free plan, Frankfurt, 28 Dec 2026. 401 without or with a forged token, 403 for a student on admin routes, CORS only for the web origin. The parallel run slightly missed the 2 s target on 0.1 CPU. |
| Hosted chat (LIVE-03) | 20 requests, 0 errors, p90 1.84 s; 13/15 expected pages, 5/5 refusals | Groq `openai/gpt-oss-120b`, 29 Dec 2026, demo student on the live site. One question was answered as insufficient (allowed) and one cited page 3 instead of page 4; this answer goes to the human review. |

### Acceptance still open

NFR-03 requires review of hosted logs. NFR-05 is met on the live site (LIVE-03). NFR-04 needs a load test with ten accounts on the cloud, and NFR-06, NFR-08 and NFR-10 need human assessment. NFR-11–12 still require a branded Safari check and complete keyboard walkthrough. The cloud release works and Render deploys every commit to main (NFR-14). NFR-13 still needs a protected main branch and NFR-15 an independent setup. Recheck all official records periodically for NFR-16 and measure actual provider spending for NFR-17. Student evaluation is pending. The [50-session local stress test](evidence/stress.json) used one shared demo identity and completed 3,500 reads with zero errors and p95 293.3 ms.
