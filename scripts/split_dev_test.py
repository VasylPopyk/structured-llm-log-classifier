"""Split labeled data/real/to_label.csv into dev.csv and test.csv using a fixed seed.

Also creates a 10-row blind sample from dev.csv for inter-rater/relabeling agreement.
"""
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
IN_CSV = BASE_DIR / "data" / "real" / "to_label.csv"
DEV_CSV = BASE_DIR / "data" / "real" / "dev.csv"
TEST_CSV = BASE_DIR / "data" / "real" / "test.csv"
BLIND_CSV = BASE_DIR / "data" / "real" / "blind_sample_10.csv"
BLIND_KEY_CSV = BASE_DIR / "data" / "real" / ".blind_key_do_not_open.csv"

SEED = 42
TEST_RATIO = 0.30
VALID_LABELS = {"NORMAL", "WARNING", "CRITICAL", "SUSPICIOUS"}


def main() -> None:
    if not IN_CSV.exists():
        raise FileNotFoundError(f"Missing input file: {IN_CSV}")

    with IN_CSV.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        if not fieldnames or "label" not in fieldnames or "raw_line" not in fieldnames:
            raise ValueError("to_label.csv must contain 'raw_line' and 'label' columns.")
        rows = list(reader)

    # Ensure every row has a valid label before splitting
    bad_rows = [
        r.get("line_number", idx)
        for idx, r in enumerate(rows, start=1)
        if (r.get("label") or "").strip().upper() not in VALID_LABELS
    ]
    if bad_rows:
        raise ValueError(
            f"{len(bad_rows)} rows have missing or invalid labels (e.g. line_number={bad_rows[:5]}). "
            "Complete Step 2 hand labeling before running this split."
        )

    for r in rows:
        r["label"] = r["label"].strip().upper()

    # Stratified split by label with fixed seed
    rng = random.Random(SEED)
    by_label: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        by_label[r["label"]].append(r)

    dev_rows: list[dict[str, str]] = []
    test_rows: list[dict[str, str]] = []

    for label in sorted(by_label):
        group = list(by_label[label])
        rng.shuffle(group)
        n_test = 0 if len(group) == 1 else max(1, round(len(group) * TEST_RATIO))
        test_rows.extend(group[:n_test])
        dev_rows.extend(group[n_test:])

    rng.shuffle(dev_rows)
    rng.shuffle(test_rows)

    for out_path, subset in [(DEV_CSV, dev_rows), (TEST_CSV, test_rows)]:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(subset)

    # Export 10-row blind sample from dev.csv for Task 4 (preserving line_number + raw_line only)
    sample_size = min(10, len(dev_rows))
    blind_rows = rng.sample(dev_rows, sample_size)

    with BLIND_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["blind_id", "line_number", "raw_line", "relabel", "relabel_reason"])
        writer.writeheader()
        for idx, r in enumerate(blind_rows, start=1):
            writer.writerow({
                "blind_id": idx,
                "line_number": r.get("line_number", ""),
                "raw_line": r["raw_line"],
                "relabel": "",
                "relabel_reason": "",
            })

    with BLIND_KEY_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["blind_id", "line_number", "original_label", "raw_line"])
        writer.writeheader()
        for idx, r in enumerate(blind_rows, start=1):
            writer.writerow({
                "blind_id": idx,
                "line_number": r.get("line_number", ""),
                "original_label": r["label"],
                "raw_line": r["raw_line"],
            })

    dev_counts = Counter(r["label"] for r in dev_rows)
    print(f"Total rows:   {len(rows)}")
    print(f"Dev rows:     {len(dev_rows)} -> {DEV_CSV}")
    print(f"Test rows:    {len(test_rows)} -> {TEST_CSV} (do not inspect until final eval)")
    print(f"Dev counts:   {dict(dev_counts)}")
    print(f"Blind sample: {sample_size} rows -> {BLIND_CSV}")


if __name__ == "__main__":
    main()