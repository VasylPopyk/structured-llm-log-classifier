# scripts/run_dev.py
"""Run a specific prompt version on data/real/dev.csv and save results/vX_dev.csv."""
import argparse
import csv
import importlib
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.classifier import classify_log
from src.config import MODEL
from src.parsing import ParseError, ValidationError, parse_response, validate

DEV_PATH = ROOT / "data" / "real" / "dev.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a prompt version on the dev split.")
    parser.add_argument("--version", required=True, help="Prompt version tag, e.g. v1, v2, v3")
    parser.add_argument("--structured", action="store_true", help="Enable API response_schema enforcement")
    parser.add_argument("--sleep", type=float, default=6.0, help="Seconds between API calls")
    args = parser.parse_args()

    prompt_mod = importlib.import_module(f"src.prompts_{args.version}")
    system_prompt: str = prompt_mod.SYSTEM_PROMPT

    out_path = ROOT / "results" / f"{args.version}_dev.csv"
    if out_path.exists():
        raise FileExistsError(
            f"{out_path} already exists. Refusing to overwrite a previous version's results."
        )

    with DEV_PATH.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    results = []
    ok = 0

    for i, row in enumerate(rows, start=1):
        line_no = row.get("line_number", str(i))
        raw_line = row["raw_line"]
        expected = row["label"].strip().upper()
        raw_response, predicted, status = "", "", "ok"

        try:
            raw_response = classify_log(
                raw_line,
                system_prompt=system_prompt,
                model=MODEL,
                use_structured_schema=args.structured,
            )
            predicted = validate(parse_response(raw_response))["verdict"]
            if predicted == expected:
                ok += 1
        except ParseError as exc:
            status = f"parse_error: {exc}"
        except ValidationError as exc:
            status = f"validation_error: {exc}"
        except Exception as exc:
            status = f"api_error: {type(exc).__name__}: {exc}"

        if i < len(rows):
            time.sleep(args.sleep)

        results.append({
            "version": args.version,
            "structured_schema": args.structured,
            "line_number": line_no,
            "expected": expected,
            "predicted": predicted,
            "match": predicted == expected and status == "ok",
            "status": status,
            "raw_response": raw_response,
        })
        print(f"[{i:02d}/{len(rows)}] line {line_no}: expected={expected:<10} predicted={predicted or '-':<10} status={status[:45]}")

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    valid = sum(r["status"] == "ok" for r in results)
    print(f"\nVersion: {args.version} | Model: {MODEL} | Structured: {args.structured}")
    print(f"Valid JSON: {valid}/{len(results)} ({valid/len(results):.1%})")
    print(f"Accuracy:   {ok}/{len(results)} ({ok/len(results):.1%})")
    print(f"Saved:      {out_path}")


if __name__ == "__main__":
    main()