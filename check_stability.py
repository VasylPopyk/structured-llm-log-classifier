# check_stability.py
import json
from datetime import datetime, timezone
from pathlib import Path

from run_tests import RESULTS_DIR, TEST_CASES_PATH, run_benchmark


def check_stability(
    runs: int = 3,
    test_cases_path: Path = TEST_CASES_PATH,
    results_dir: Path = RESULTS_DIR,
    model: str = "gemini-3.5-flash-lite",
) -> Path:
    """Execute the full benchmark N times, compare verdicts per case, and flag drift."""
    report_paths: list[Path] = []
    reports: list[dict] = []

    for run_idx in range(1, runs + 1):
        print(f"=== Run {run_idx}/{runs} ===")
        path = run_benchmark(
            test_cases_path=test_cases_path,
            results_dir=results_dir,
            model=model,
        )
        report_paths.append(path)
        with path.open("r", encoding="utf-8") as f:
            reports.append(json.load(f))
        print()

    # Index results by case ID across runs
    cases_by_id: dict[int, dict] = {}
    for run_idx, report in enumerate(reports, start=1):
        for item in report["results"]:
            cid = item["id"]
            entry = cases_by_id.setdefault(
                cid,
                {
                    "id": cid,
                    "log_line": item["log_line"],
                    "expected_verdict": item["expected_verdict"],
                    "run_verdicts": [],
                    "run_statuses": [],
                    "run_confidences": [],
                },
            )
            verdict = item["parsed"]["verdict"] if item["parsed"] else f"ERR:{item['status']}"
            confidence = item["parsed"]["confidence"] if item["parsed"] else None
            entry["run_verdicts"].append(verdict)
            entry["run_statuses"].append(item["status"])
            entry["run_confidences"].append(confidence)

    unstable_cases = []
    stable_count = 0

    print("=== Stability Comparison Across 3 Runs ===")
    header = f"{'ID':<4} {'Expected':<11} " + " ".join(f"{'Run ' + str(i):<11}" for i in range(1, runs + 1)) + " Stable?"
    print(header)
    print("-" * len(header))

    for cid in sorted(cases_by_id):
        entry = cases_by_id[cid]
        verdicts = entry["run_verdicts"]
        is_stable = len(set(verdicts)) == 1 and all(s == "ok" for s in entry["run_statuses"])
        entry["is_stable"] = is_stable

        if is_stable:
            stable_count += 1
        else:
            unstable_cases.append(entry)

        verdict_cols = " ".join(f"{v:<11}" for v in verdicts)
        print(f"#{cid:<3} {entry['expected_verdict']:<11} {verdict_cols} {'YES' if is_stable else 'NO (CHANGED)'}")

    total_cases = len(cases_by_id)
    print(f"\nStable cases: {stable_count}/{total_cases}")

    if unstable_cases:
        print("\nCases that changed across runs:")
        for u in unstable_cases:
            print(f"- Case #{u['id']}: verdicts={u['run_verdicts']} | expected={u['expected_verdict']}")
            print(f"  Log: {u['log_line']}")
    else:
        print("\nAll cases produced identical valid verdicts across all 3 runs.")

    summary_timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stability_path = results_dir / f"stability_{summary_timestamp}.json"
    stability_report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model": model,
        "runs": runs,
        "source_reports": [str(p) for p in report_paths],
        "stable_count": stable_count,
        "total_cases": total_cases,
        "unstable_cases": unstable_cases,
        "all_cases": list(cases_by_id.values()),
    }

    with stability_path.open("w", encoding="utf-8") as f:
        json.dump(stability_report, f, indent=2, ensure_ascii=False)

    print(f"\nSaved stability report to {stability_path}")
    return stability_path


if __name__ == "__main__":
    check_stability(runs=3)