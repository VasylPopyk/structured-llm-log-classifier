"""Interactive CLI helper to hand-label data/real/to_label.csv row by row."""
import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "data" / "real" / "to_label.csv"
SPLIT_SCRIPT = BASE_DIR / "scripts" / "split_dev_test.py"

CHOICES = {
    "1": "NORMAL",
    "2": "WARNING",
    "3": "CRITICAL",
    "4": "SUSPICIOUS",
}


def save_rows(fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Missing {CSV_PATH}")

    with CSV_PATH.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    labeler = input("Enter your labeler name/initials: ").strip() or "human"
    total = len(rows)

    for idx, row in enumerate(rows, start=1):
        current = (row.get("label") or "").strip().upper()
        if current in CHOICES.values():
            continue

        print("\n" + "=" * 80)
        print(f"Row {idx}/{total} | Line #{row.get('line_number', '?')}")
        print(f"RAW: {row['raw_line']}")
        print("-" * 80)
        print("[1] NORMAL   [2] WARNING   [3] CRITICAL   [4] SUSPICIOUS   [q] Save & Quit")

        while True:
            pick = input("Label (1-4 or q): ").strip().lower()
            if pick == "q":
                save_rows(fieldnames, rows)
                print(f"Progress saved to {CSV_PATH}.")
                return
            if pick in CHOICES:
                break
            print("Invalid input. Enter 1, 2, 3, 4, or q.")

        reason = input("Reason (1 short sentence about evidence in raw_line): ").strip()
        row["label"] = CHOICES[pick]
        row["label_reason"] = reason
        row["labeler"] = labeler
        save_rows(fieldnames, rows)

    counts = Counter(r["label"] for r in rows)
    print("\nAll rows labeled!")
    print(f"Total: {total} | Counts: {dict(counts)}")

    run_split = input("Run scripts/split_dev_test.py now? (y/n): ").strip().lower()
    if run_split == "y":
        subprocess.run([sys.executable, str(SPLIT_SCRIPT)], check=True)


if __name__ == "__main__":
    main()