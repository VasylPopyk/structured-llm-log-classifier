"""Parse Linux syslog lines and draw a systematic sample for hand labeling.

Output: data/real/to_label.csv with empty label columns.
"""
import csv
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_LOG = BASE_DIR / "data" / "raw" / "Linux_2k.log"
OUT_CSV= BASE_DIR / "data" / "real" / "to_label.csv"
STEP = 40

LINE_RE = re.compile(
    r"^(?P<month>\w{3})\s+(?P<day>\d{1,2})\s+(?P<time>\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+(?P<program>[^\s\[:(]+)"
    r"(?:\((?P<module>[^)]*)\))?"
    r"(?:\[(?P<pid>\d+)\])?:\s*(?P<message>.*)$"
)
RHOST_RE = re.compile(r"rhost=(\s*)")
USER_RE = re.compile(r"\buser[= ](\S+)")

def parse_line(raw: str) -> dict | None:
    m = LINE_RE.match(raw)
    if not m:
        return None
    msg = m.group("message")
    rhost = RHOST_RE.search(msg)
    user = USER_RE.search(msg)
    return {
        "timestamp": f'{m.group("month")} {m.group("day")} {m.group("time")}',
        "host": m.group("host"),
        "program": m.group("program"),
        "module": m.group("module") or "",
        "pid": m.group("pid") or "",
        "user": user.group(1) if user else "",
        "rhost": rhost.group(1) if rhost else "",
        "message": msg,
    }

def main() -> None:
    lines = RAW_LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    parsed_count = 0
    unparsed = []
    programs = Counter()
    rows = []

    for n, raw in enumerate(lines, start=1):
        fields = parse_line(raw)
        if fields is None:
            unparsed.append((n, raw))
            continue
        parsed_count += 1
        programs[fields["program"]] += 1
        if (n - 1) % STEP == 0:
            rows.append({"line_number": n, **fields, "raw_line": raw})

    print(f"Total lines:    {len(lines)}")
    print(f"Parsed:         {parsed_count}")
    print(f"Unparsed:       {len(unparsed)}")
    print(f"Programs:       {dict(programs.most_common(10))}")
    print(f"Sampled lines:  {len(rows)} (every {STEP}th, starting at line 1)")
    for n, raw in unparsed[:5]:
        print(f"  unparsed line {n}: {raw[:120]}")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "line_number", "timestamp", "host", "program", "module", "pid",
        "user", "rhost", "message", "raw_line",
        "label", "label_reason", "labeler",
    ]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            row.update({"label": "", "label_reason": "", "labeler": ""})
            writer.writerow(row)
    print(f"Wrote {OUT_CSV}")


if __name__ == "__main__":
    main()