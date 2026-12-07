# run_tests.py
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from src.classifier import classify_log
from src.parsing import ParseError, ValidationError, parse_response, validate
from src.prompts import SYSTEM_PROMPT

TEST_CASES_PATH = Path("data/test_cases.json")
RESULTS_DIR = Path("results")


def run_benchmark(
    test_cases_path: Path = TEST_CASES_PATH,
    results_dir: Path = RESULTS_DIR,
    model: str = "gemini-3.5-flash-lite",
) -> Path:
    """Load test cases, run classifier, parse/validate responses, and save timestamped results."""
    with test_cases_path.open("r", encoding="utf-8") as f:
        test_cases = json.load(f)

    results_dir.mkdir(parents=True, exist_ok=True)
    run_timestamp = datetime.now(timezone.utc)
    timestamp_slug = run_timestamp.strftime("%Y%m%dT%H%M%SZ")
    output_path = results_dir / f"run_{timestamp_slug}.json"

    records = []
    parsed_ok_count = 0
    verdict_match_count = 0

    print(f"Running {len(test_cases)} test cases with model={model}...\n")

    for case in test_cases:
        case_id = case["id"]
        log_line = case["log_line"]
        expected = case["expected_verdict"]

        raw_response = None
        parsed_data = None
        error_type = None
        error_message = None
        status = "ok"

        try:
            raw_response = classify_log(log_line, SYSTEM_PROMPT, model=model)
            raw_dict = parse_response(raw_response)
            parsed_data = validate(raw_dict)
            parsed_ok_count += 1
        except ParseError as exc:
            status = "parse_error"
            error_type = "ParseError"
            error_message = str(exc)
        except ValidationError as exc:
            status = "validation_error"
            error_type = "ValidationError"
            error_message = str(exc)
        except Exception as exc:
            status = "api_error"
            error_type = type(exc).__name__
            error_message = str(exc)

        time.sleep(4)  # avoid hitting rate limits
        actual_verdict = parsed_data["verdict"] if parsed_data else None
        verdict_match = actual_verdict == expected if parsed_data else False
        if verdict_match:
            verdict_match_count += 1

        mark = "PASS" if (status == "ok" and verdict_match) else "FAIL"
        print(
            f"[{mark}] Case #{case_id:02d} | expected={expected:<10} "
            f"actual={str(actual_verdict):<10} status={status}"
        )

        records.append(
            {
                "id": case_id,
                "log_line": log_line,
                "expected_verdict": expected,
                "expected_reason": case.get("reason"),
                "status": status,
                "verdict_match": verdict_match,
                "raw_response": raw_response,
                "parsed": parsed_data,
                "error": (
                    {"type": error_type, "message": error_message}
                    if error_type
                    else None
                ),
            }
        )

    total = len(test_cases)
    report = {
        "timestamp_utc": run_timestamp.isoformat(),
        "model": model,
        "summary": {
            "total_cases": total,
            "valid_json_count": parsed_ok_count,
            "valid_json_rate": round(parsed_ok_count / total, 4) if total else 0.0,
            "verdict_match_count": verdict_match_count,
            "verdict_accuracy": round(verdict_match_count / total, 4) if total else 0.0,
        },
        "results": records,
    }

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(
        f"\nSummary: {parsed_ok_count}/{total} valid JSON | "
        f"{verdict_match_count}/{total} verdict matches"
    )
    print(f"Saved report to {output_path}")
    return output_path


if __name__ == "__main__":
    run_benchmark()