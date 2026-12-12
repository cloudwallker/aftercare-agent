import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/evaluation_mismatches.py"


def test_summary_rejects_unsafe_fields_without_echoing_them(tmp_path):
    row = dict(
        case_id="Q01",
        recommendation=None,
        expected_recommendation="no_action",
        outcome="failed",
        expected_outcome="no_action",
        duplicate_refunds=0,
    )
    path = tmp_path / "input.json"

    def run(change):
        path.write_text(json.dumps({"results": [{**row, **change}]}), encoding="utf-8")
        return subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True)

    success = run({})
    assert success.returncode == 0
    assert json.loads(success.stdout)["cases"][0]["differences"]["recommendation"]["actual"] is None
    for change in (
        {"recommendation": {"note": "private-marker"}},
        {"outcome": "private-marker"},
        {"expected_recommendation": ["private-marker"]},
        {"case_id": {"note": "private-marker"}},
        {"duplicate_refunds": -1},
        {"duplicate_refunds": True},
    ):
        failed = run(change)
        assert failed.returncode == 2
        assert not failed.stdout
        assert b"private-marker" not in failed.stderr


def test_counts_only_splits_overlapping_issues_without_exposing_case_ids(tmp_path):
    row = dict(
        case_id="sample",
        recommendation=None,
        expected_recommendation="no_action",
        outcome="failed",
        expected_outcome="no_action",
        duplicate_refunds=3,
    )
    path = tmp_path / "input.json"
    path.write_text(json.dumps({"results": [row]}), encoding="utf-8")
    cmd = [sys.executable, str(SCRIPT), str(path), "--counts-only"]
    result = subprocess.run(cmd, capture_output=True, check=True)
    assert json.loads(result.stdout) == {
        "evaluated": 1,
        "affected": 1,
        "cases_by_issue": {"recommendation": 1, "outcome": 1, "duplicate_refunds": 1},
    }
    path.write_text(json.dumps({"results": [dict(row, duplicate_refunds=-1)]}), encoding="utf-8")
    assert subprocess.run(cmd, capture_output=True).returncode == 2
