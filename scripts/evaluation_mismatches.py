"""Inspect saved refund evaluations for decision errors and duplicate refunds.

Only case IDs and decision labels are included.
"""

import argparse
import json
import re
from pathlib import Path

RECOMMENDATIONS = {"recommend_refund", "no_action"}
OUTCOMES = {"refunded", "no_action", "succeeded", "rejected", "failed", "manual_review"}


def summarize(data, counts_only=False):
    counts = {"recommendation": 0, "outcome": 0, "duplicate_refunds": 0}
    affected = 0
    issues = []
    rows = data["results"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("a completed evaluation with result rows is required")
    for row in rows:
        case_id = row["case_id"]
        if not isinstance(case_id, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", case_id
        ):
            raise ValueError("invalid case ID")
        duplicates = row["duplicate_refunds"]
        if type(duplicates) is not int or duplicates < 0:
            raise ValueError("duplicate refunds must be a non-negative integer")
        differences = {}
        for field, labels in (("recommendation", RECOMMENDATIONS), ("outcome", OUTCOMES)):
            expected = row["expected_" + field]
            actual = row[field]
            if not isinstance(expected, str) or expected not in labels:
                raise ValueError("invalid expected decision label")
            if not (field == "recommendation" and actual is None):
                if not isinstance(actual, str) or actual not in labels:
                    raise ValueError("invalid actual decision label")
            if actual != expected:
                differences[field] = {"expected": expected, "actual": actual}
        if duplicates:
            differences["duplicate_refunds"] = duplicates
        if differences:
            affected += 1
            if counts_only:
                for category in differences:
                    counts[category] += 1
            else:
                issues.append({"case_id": case_id, "differences": differences})
    if counts_only:
        return {"evaluated": len(rows), "affected": affected, "cases_by_issue": counts}
    return {"evaluated": len(rows), "affected": len(issues), "cases": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to the saved input file")
    parser.add_argument("--counts-only", action="store_true",
                        help="Count affected cases by issue without printing IDs or decisions")
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        result = summarize(data, counts_only=args.counts_only)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
