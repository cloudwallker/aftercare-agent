"""Inspect a saved evaluation for recommendation errors, outcome errors and duplicate refunds. Only case IDs and decision labels are included."""
import argparse
import json
from pathlib import Path


def summarize(data):
    issues = []
    rows = data["results"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("a completed evaluation with result rows is required")
    for row in rows:
        differences = {}
        for field in ("recommendation", "outcome"):
            expected = row["expected_" + field]
            if row[field] != expected:
                differences[field] = {"expected": expected, "actual": row[field]}
        if row["duplicate_refunds"]:
            differences["duplicate_refunds"] = row["duplicate_refunds"]
        if differences:
            issues.append({"case_id": row["case_id"], "differences": differences})
    return {"evaluated": len(rows), "affected": len(issues), "cases": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to the saved input file")
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        result = summarize(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
