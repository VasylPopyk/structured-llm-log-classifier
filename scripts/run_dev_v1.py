"""Run the frozen v1 prompt on the dev split only.

Writes results/v1_dev.csv with one row per dev line.
Does NOT touch test.csv or the blind key.
"""
import csv
import sys
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.classifier import classify_log
from src.config import MODEL
from src.parsing import ParseError, ValidationError, parse_response, validate
from src.prompts_v1 import SYSTEM_PROMPT  # frozen v1, not src.prompts

DEV_PATH = ROOT / "data" / "real" / "dev.csv"
OUT_PATH = ROOT / "results" / "v1_dev.csv"


def main() -> None:
    with DEV_PATH.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results = []
    ok = 0

    for i, row in enumerate(rows, start=1):
        line_no = row.get("line_number", i)
        raw_line = row["raw_line"]
        expected = row["label"]
        raw_response, predicted, status = "", "", "ok"

        try:
            raw_response = classify_log(raw_line, SYSTEM_PROMPT, model=MODEL)
            predicted = validate(parse_response(raw_response))["verdict"]
            ok += 1 if predicted == expected else 0
        except ParseError as exc:
            status = f"parse_error: {exc}"
        except ValidationError as exc:
            status = f"validation_error: {exc}"
        except Exception as exc:  # API errors are recorded, never counted as verdicts
            status = f"api_error: {type(exc).__name__}"

        time.sleep(6)  # avoid hitting rate limits
        results.append({
            "line_number": line_no,
            "expected": expected,
            "predicted": predicted,
            "match": predicted == expected and status == "ok",
            "status": status,
            "raw_response": raw_response,
        })
        print(f"[{i:02d}/{len(rows)}] line {line_no}: expected={expected} predicted={predicted or '-'} status={status[:40]}")

    with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    valid = sum(r["status"] == "ok" for r in results)
    print(f"Model: {MODEL}")
    print(f"Valid responses: {valid}/{len(results)}")
    print(f"Verdict matches: {ok}/{len(results)} (accuracy {ok/len(results):.3f})")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()