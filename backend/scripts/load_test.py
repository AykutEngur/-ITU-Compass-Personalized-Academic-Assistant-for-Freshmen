"""Performance, load and stress tests PERF-01, PERF-02/03, LOAD-01 and STRESS-01 (Test Specification, Sections 3.2 and 3.3).

Run against a freshly seeded server, for example:

    python -m scripts.seed_demo
    uvicorn app.main:app --port 8000            # in a second terminal
    python -m scripts.load_test --all           # or --perf, --chat, --load, --stress

The script logs in as the demo student Can, sends the routine GET requests of the dashboard flow and
prints the number of requests, errors, latency percentiles and throughput for each test, with PASS or FAIL
against the criterion of the test plan. Use --out results.json to keep the raw numbers as evidence.
"""
import argparse
import json
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

CAN = ("can@demo.itucompass.dev", "Demo12345")
ROUTINE = [
    "/api/dashboard", "/api/profile", "/api/profile/courses", "/api/planner/guidance",
    "/api/graduation", "/api/conversations", "/api/saved-items",
]
QUESTIONS = os.path.join(os.path.dirname(__file__), "..", "eval", "questions.json")


def percentile(values, p):
    """Nearest-rank percentile in milliseconds."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def login(client, email=CAN[0]):
    r = client.post("/api/auth/login", json={"email": email, "password": CAN[1]})
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def user_session(base_url, rounds, email):
    """One simulated user: log in, then repeat the routine requests. Returns (latency ms, status) pairs."""
    results = []
    with httpx.Client(base_url=base_url, timeout=30) as client:
        headers = login(client, email)
        for _ in range(rounds):
            for path in ROUTINE:
                start = time.perf_counter()
                try:
                    status = client.get(path, headers=headers).status_code
                except httpx.HTTPError:
                    status = 0
                results.append(((time.perf_counter() - start) * 1000, status))
    return results


def summarize(test_id, results, seconds, criterion_ms, percentile_name="p95"):
    latencies = [ms for ms, _ in results]
    errors = sum(1 for _, status in results if not 200 <= status < 300)
    server_errors = sum(1 for _, status in results if status == 0 or status >= 500)
    p = 90 if percentile_name == "p90" else 95
    value = percentile(latencies, p)
    summary = {
        "test_id": test_id,
        "requests": len(results),
        "errors": errors,
        "server_errors": server_errors,
        "p50_ms": round(percentile(latencies, 50), 1),
        percentile_name + "_ms": round(value, 1),
        "max_ms": round(max(latencies), 1),
        "throughput_rps": round(len(results) / seconds, 1) if seconds else None,
    }
    if criterion_ms is None:  # STRESS-01: only no server error and no crash
        summary["result"] = "PASS" if server_errors == 0 else "FAIL"
    else:
        summary["result"] = "PASS" if errors == 0 and value <= criterion_ms else "FAIL"
    print(f"{test_id}: {summary}")
    return summary


def run_users(base_url, test_id, users, rounds, criterion_ms):
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=users) as pool:
        sessions = list(pool.map(lambda i: user_session(base_url, rounds,
            f"load{i}@demo.itucompass.dev" if test_id == "LOAD-01" else CAN[0]), range(users)))
    seconds = time.perf_counter() - start
    return summarize(test_id, [r for s in sessions for r in s], seconds, criterion_ms)


def run_chat(base_url, test_id):
    with open(QUESTIONS, encoding="utf-8") as f:
        questions = [q["question"] for q in json.load(f)["questions"]]
    results = []
    start_all = time.perf_counter()
    with httpx.Client(base_url=base_url, timeout=60) as client:
        headers = login(client)
        for question in questions:
            start = time.perf_counter()
            try:
                response = client.post("/api/assistant/ask", headers=headers, json={"question": question})
                status = response.status_code
                if test_id == "PERF-03" and status == 200 and response.json()["reply"]["evidence_status"] == "SERVICE_ERROR":
                    status = 503
            except httpx.HTTPError:
                status = 0
            results.append(((time.perf_counter() - start) * 1000, status))
    return summarize(test_id, results, time.perf_counter() - start_all, 15000, "p90")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--perf", action="store_true", help="PERF-01: 1 user, 10 rounds of the 7 routine requests")
    parser.add_argument("--chat", action="store_true", help="PERF-02 (or PERF-03 with --llm): the evaluation questions one by one")
    parser.add_argument("--llm", action="store_true", help="the server has LLM_API_URL and EMBEDDING_API_URL set (PERF-03)")
    parser.add_argument("--load", action="store_true", help="LOAD-01: 10 concurrent users, 10 rounds each")
    parser.add_argument("--stress", action="store_true", help="STRESS-01: 50 concurrent users, 10 rounds each")
    parser.add_argument("--all", action="store_true", help="run PERF-01, the chat test, LOAD-01 and STRESS-01")
    parser.add_argument("--out", help="write the summaries to this JSON file")
    args = parser.parse_args()

    summaries = []
    if args.perf or args.all:
        summaries.append(run_users(args.base_url, "PERF-01", users=1, rounds=10, criterion_ms=2000))
    if args.chat or args.all:
        summaries.append(run_chat(args.base_url, "PERF-03" if args.llm else "PERF-02"))
    if args.load or args.all:
        summaries.append(run_users(args.base_url, "LOAD-01", users=10, rounds=10, criterion_ms=2000))
    if args.stress or args.all:
        summaries.append(run_users(args.base_url, "STRESS-01", users=50, rounds=10, criterion_ms=None))
    if not summaries:
        parser.print_help()
        return 1
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(summaries, f, indent=2)
    return 0 if all(s["result"] == "PASS" for s in summaries) else 1


if __name__ == "__main__":
    raise SystemExit(main())
