"""Run measurable product acceptance tests; machine-readable builder evidence."""
from __future__ import annotations

import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evidencegate.engine import evaluate  # noqa: E402


def cli(*args):
    return subprocess.run([sys.executable, "-m", "evidencegate", *args], cwd=ROOT,
                          capture_output=True, text=True, check=False)


def main():
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    results = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    failed = {test.id().rsplit(".", 1)[-1] for test, _ in results.failures + results.errors}
    unrun = {test.id().rsplit(".", 1)[-1] for test, _ in results.skipped}
    # Load and flatten independently to ensure a renamed or dropped test cannot pass a criterion.
    def names(suite):
        for entry in suite:
            if isinstance(entry, unittest.TestSuite):
                yield from names(entry)
            else:
                yield entry.id().rsplit(".", 1)[-1]
    collected = set(names(unittest.defaultTestLoader.discover(str(ROOT / "tests"))))
    def checks(*test_names):
        return all(name in collected and name not in failed | unrun for name in test_names)
    positive = cli("examples/suite.json")
    negative = cli("examples/block.json")
    bad = cli("missing.json")
    repeated = cli("examples/suite.json")
    report = evaluate(ROOT / "examples/suite.json")
    assertions = [check for case in report["cases"] for check in case["checks"]]
    requirements = [
        ("AC01", positive.returncode == 0 and report["decision"] == "PASS" and
         len(report["cases"]) == 2 and len(assertions) == 8 and all(c["passed"] for c in assertions),
         "CLI pass, 2 cases, 8 assertions"),
        ("AC02", negative.returncode == 1 and checks("test_required_case_overrides_threshold"),
         "CLI block and required-case override"),
        ("AC03", checks("test_optional_failure_threshold", "test_optional_failure_blocks_when_threshold_unmet"),
         "Threshold boundary regression tests"),
        ("AC04", bad.returncode == 2 and checks("test_duplicate_key_invalid_json", "test_nonfinite_json_number",
                                               "test_unknown_operation", "test_absent_value_rejected", "test_pointer_bad_escape"),
         "Invalid fixture and assertions rejected"),
        ("AC05", checks("test_metadata_only"), "Metadata-only synthetic token exclusion"),
        ("AC06", checks("test_fixture_traversal", "test_symlink_escape"), "Traversal and symlink regression"),
        ("AC07", positive.stdout == repeated.stdout and positive.returncode == repeated.returncode == 0,
         "Identical CLI output across executions"),
        ("AC08", checks("test_cli_report_exclusive"), "Report overwrite protection"),
        ("AC09", results.wasSuccessful() and results.testsRun >= 23 and not results.skipped,
         f"{results.testsRun} tests, {len(results.failures)} failures, {len(results.errors)} errors"),
        ("AC10", positive.returncode == 0, "Offline source entry point verified; wheel installation separate review"),
    ]
    output = {"schema_version": 1, "eval_status": "PASS" if all(item[1] for item in requirements) else "BLOCK",
              "scope": "builder self-evaluation only", "pm_review": "PENDING", "independent_qa": "PENDING",
              "release_decision": "HOLD",
              "criteria": [{"id": key, "status": "PASS" if passed else "FAIL", "evidence": evidence}
                           for key, passed, evidence in requirements]}
    # AC10 installed CLI is a separate release proof, not silently counted as verified.
    output["criteria"][-1]["additional_release_check"] = "Wheel install+CLI must be independently verified"
    print(json.dumps(output, indent=2))
    return 0 if output["eval_status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
