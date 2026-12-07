# scripts/score_dev.py
"""Compute per-class Precision, Recall, F1, Macro-F1, and Confusion Matrix offline."""
import argparse
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ["NORMAL", "WARNING", "CRITICAL", "SUSPICIOUS"]


def load_ground_truth(gt_path: Path | None) -> dict[str, str]:
    if gt_path is None:
        return {}
    with gt_path.open(encoding="utf-8") as f:
        return {
            row["line_number"]: row["label"].strip().upper()
            for row in csv.DictReader(f)
        }


def score_file(csv_path: Path, gt_map: dict[str, str]) -> None:
    with csv_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        line_no = r.get("line_number", "")
        if line_no in gt_map:
            r["expected"] = gt_map[line_no]
        else:
            r["expected"] = r["expected"].strip().upper()

    total = len(rows)
    valid_rows = [r for r in rows if r["status"] == "ok"]
    invalid_rows = [r for r in rows if r["status"] != "ok"]
    matches = sum(1 for r in valid_rows if r["expected"] == r["predicted"])

    print(f"=== Report: {csv_path.name} ===")
    print(f"Total rows: {total} | Valid JSON: {len(valid_rows)}/{total} ({len(valid_rows)/total:.1%}) | Errors: {len(invalid_rows)}")
    print(f"Overall Accuracy (all rows):   {matches}/{total} ({matches/total:.1%})")
    if valid_rows:
        print(f"Accuracy (valid JSON only):    {matches}/{len(valid_rows)} ({matches/len(valid_rows):.1%})")

    print("\nPer-Class Metrics (invalid/error outputs count as False Negatives):")
    print(f"{'Class':<12} {'Support':>7} {'TP':>5} {'FP':>5} {'FN':>5} {'Prec':>7} {'Recall':>7} {'F1':>7}")
    print("-" * 62)

    f1_scores = []
    for cls in LABELS:
        support = sum(1 for r in rows if r["expected"] == cls)
        tp = sum(1 for r in valid_rows if r["expected"] == cls and r["predicted"] == cls)
        fp = sum(1 for r in valid_rows if r["expected"] != cls and r["predicted"] == cls)
        fn = support - tp

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        if support > 0:
            f1_scores.append(f1)

        print(f"{cls:<12} {support:>7} {tp:>5} {fp:>5} {fn:>5} {prec:>7.3f} {rec:>7.3f} {f1:>7.3f}")

    macro_f1 = sum(f1_scores) / len(f1_scores) if f1_scores else 0.0
    print("-" * 62)
    print(f"Macro-F1 (across {len(f1_scores)} present classes): {macro_f1:.3f}\n")

    cm = Counter((r["expected"], r["predicted"]) for r in valid_rows)
    header = f"{'Expected \\ Pred':<15} " + " ".join(f"{c:<10}" for c in LABELS)
    print("Confusion Matrix (valid JSON rows):")
    print(header)
    for exp in LABELS:
        counts = " ".join(f"{cm[(exp, pred)]:<10}" for pred in LABELS)
        print(f"{exp:<15} {counts}")

    if invalid_rows:
        print("\nNon-OK rows:")
        for r in invalid_rows:
            print(f"  line {r['line_number']}: expected={r['expected']} | {r['status']}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Score one or more results/vX_dev.csv files.")
    parser.add_argument("files", nargs="+", type=Path, help="Paths to vX_dev.csv files")
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=ROOT / "data" / "real" / "dev.csv",
        help="Path to dev.csv for current ground-truth labels",
    )
    args = parser.parse_args()
    gt_map = load_ground_truth(args.ground_truth)
    for p in args.files:
        score_file(p, gt_map)


if __name__ == "__main__":
    main()