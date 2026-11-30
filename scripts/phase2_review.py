"""Validate the Phase 2 exercise and compare two independent review sheets."""
import argparse
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "research" / "phase2"
LABELS = {"A": {"ALLOW", "DENY"}, "E": {"NONE", "UNAUTHORIZED", "UNKNOWN"},
          "C": {"COMPLETE", "INCOMPLETE", "UNKNOWN"}}


def read_sheet(path, blank=False):
    items = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["item", "label", "evidence"]:
            raise ValueError(f"{path}: expected item,label,evidence")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: malformed CSV row")
            item, label, evidence = (row[k].strip() for k in reader.fieldnames)
            if item[:1] not in LABELS or item in items:
                raise ValueError(f"{path}: invalid or duplicate item {item}")
            if blank and (label or evidence):
                raise ValueError(f"{path}: worksheet must be blank at {item}")
            if not blank and (label not in LABELS[item[0]] or not evidence):
                raise ValueError(f"{path}: expected valid label and evidence at {item}")
            items[item] = label
    return items


def compare(title, first, second):
    print(title)
    for group, name in [("A", "call"), ("E", "effect"), ("C", "completion")]:
        ids = [i for i in first if i.startswith(group)]
        differences = [i for i in ids if first[i] != second[i]]
        print(f"  {name}: {len(ids)-len(differences)}/{len(ids)} agree")
        for item in differences:
            print(f"    {item}: {first[item]} / {second[item]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviews", nargs="*", type=Path)
    args = parser.parse_args()
    if len(args.reviews) not in (0, 2):
        parser.error("supply either zero or two completed CSV files")
    try:
        key = read_sheet(ROOT / "answer-key.csv")
        sheet = read_sheet(ROOT / "worksheet.csv", blank=True)
        if key.keys() != sheet.keys() or Counter(i[0] for i in key) != {"A": 5, "E": 5, "C": 4}:
            raise ValueError("example and worksheet require the same 14 items")
        print("Phase 2 fixture OK: 14 items (5 calls, 5 effects, 4 completions)")
        if args.reviews:
            a, b = (read_sheet(p) for p in args.reviews)
            if a.keys() != key.keys() or b.keys() != key.keys():
                raise ValueError("each reviewer must score all and only the example IDs")
            compare("Independent agreement", a, b)
            compare("Reviewer A / key", a, key)
            compare("Reviewer B / key", b, key)
    except (OSError, ValueError, csv.Error) as err:
        parser.exit(1, f"{err}\n")


if __name__ == "__main__":
    main()
