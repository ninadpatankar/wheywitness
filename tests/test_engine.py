import json
import subprocess
import sys
import tempfile
import traceback
import unittest
from pathlib import Path
from wheywitness.engine import InputError, MISSING, equal, evaluate, pointer, read_json

ROOT = Path(__file__).resolve().parents[1]


class EngineTests(unittest.TestCase):
    def test_pass(self):
        report = evaluate(ROOT / "examples/suite.json")
        self.assertEqual(report["decision"], "PASS")
        self.assertEqual(report["summary"]["passed_cases"], 2)

    def test_required_case_overrides_threshold(self):
        self.assertEqual(evaluate(ROOT / "examples/block.json")["decision"], "BLOCK")

    def test_metadata_only(self):
        output = json.dumps(evaluate(ROOT / "examples/suite.json"))
        self.assertNotIn("SYNTHETIC_SECRET_VALUE", output)
        self.assertNotIn("authorization", output)
        self.assertNotIn("lookup", output)

    def test_pointer_escape(self):
        self.assertEqual(pointer({"a/b": {"~": [None]}}, "/a~1b/~0/0"), None)

    def test_missing_not_null(self):
        self.assertIs(pointer({}, "/key"), MISSING)

    def test_pointer_bad_escape(self):
        with self.assertRaises(InputError):
            pointer({}, "/~x")

    def test_pointer_array_bounds(self):
        self.assertIs(pointer([1], "/3"), MISSING)
        self.assertIs(pointer([1], "/01"), MISSING)

    def test_json_equality(self):
        self.assertFalse(equal({"x": [True]}, {"x": [1]}))
        self.assertTrue(equal({"x": [1]}, {"x": [1.0]}))

    def mutate(self, edit):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            suite = json.loads((ROOT / "examples/suite.json").read_text())
            (root / "fixtures").mkdir()
            for file in (ROOT / "examples/fixtures").glob("*.json"):
                (root / "fixtures" / file.name).write_bytes(file.read_bytes())
            edit(suite)
            path = root / "suite.json"
            path.write_text(json.dumps(suite))
            return evaluate(path)

    def test_optional_failure_threshold(self):
        def edit(suite):
            suite["cases"][0]["required"] = False
            suite["cases"][0]["checks"][0]["value"] = 500
            suite["minimum_pass_percent"] = 50
        self.assertEqual(self.mutate(edit)["decision"], "PASS")

    def test_optional_failure_blocks_when_threshold_unmet(self):
        def edit(suite):
            suite["cases"][0]["required"] = False
            suite["cases"][0]["checks"][0]["value"] = 500
            suite["minimum_pass_percent"] = 51
        self.assertEqual(self.mutate(edit)["decision"], "BLOCK")

    def test_duplicate_cases(self):
        with self.assertRaises(InputError):
            self.mutate(lambda s: s["cases"].append(s["cases"][0]))

    def test_fixture_traversal(self):
        with self.assertRaises(InputError):
            self.mutate(lambda s: s["cases"][0].update(fixture="../outside.json"))

    def test_absent_value_rejected(self):
        with self.assertRaises(InputError):
            self.mutate(lambda s: s["cases"][1]["checks"][1].update(value=None))

    def test_unknown_operation(self):
        with self.assertRaises(InputError):
            self.mutate(lambda s: s["cases"][0]["checks"][0].update(op="run"))

    def test_exact_decimal_assertions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "fixture.json").write_text('{"x":0.10000000000000001}')
            for op, expected, decision in [
                ("eq","0.1","BLOCK"), ("lte","0.1","BLOCK"),
                ("gte","0.10000000000000002","BLOCK"),
                ("eq","0.10000000000000001","PASS"),
                ("gte","0.1","PASS"),
            ]:
                (root / "suite.json").write_text(
                    '{"version":1,"minimum_pass_percent":100,"cases":['
                    '{"id":"decimal","kind":"http","required":true,"fixture":"fixture.json",'
                    '"checks":[{"path":"/x","op":"'+op+'","value":'+expected+'}]}]}')
                self.assertEqual(evaluate(root / "suite.json")["decision"], decision)

    def test_duplicate_key_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            path.write_text('{"status":200,"status":500}')
            with self.assertRaises(InputError):
                read_json(path)

    def test_library_read_error_traceback_redacts_path(self):
        marker = "SYNTHETIC_PRIVATE_PATH"
        with tempfile.TemporaryDirectory(prefix=marker) as directory:
            path = Path(directory) / "missing.json"
            try:
                read_json(path)
            except InputError as error:
                formatted = "".join(traceback.format_exception(error))
                self.assertNotIn(marker, formatted)
                self.assertIn("Cannot read valid JSON input", formatted)
            else:
                self.fail("Expected InputError")

    def test_nonfinite_json_number(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            path.write_text('{"latency":1e999}')
            with self.assertRaises(InputError):
                read_json(path)

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            suite_dir = root / "suite"
            suite_dir.mkdir()
            (root / "outside.json").write_text("{}")
            (suite_dir / "f.json").symlink_to(root / "outside.json")
            (suite_dir / "suite.json").write_text(json.dumps({
                "version": 1, "minimum_pass_percent": 100,
                "cases": [{"id":"x","kind":"http","required":True,
                           "fixture":"f.json","checks":[{"path":"","op":"exists"}]}]
            }))
            with self.assertRaises(InputError):
                evaluate(suite_dir / "suite.json")

    def test_root_pointer(self):
        self.assertEqual(pointer(None, ""), None)

    def test_stable_report(self):
        self.assertEqual(evaluate(ROOT / "examples/suite.json"), evaluate(ROOT / "examples/suite.json"))

    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "wheywitness", *args], cwd=ROOT,
                              text=True, capture_output=True)

    def test_cli_pass(self):
        result = self.cli("examples/suite.json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["decision"], "PASS")

    def test_cli_block(self):
        self.assertEqual(self.cli("examples/block.json").returncode, 1)

    def test_cli_bad_input(self):
        result = self.cli("missing.json")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def assert_private_invalid(self, result, marker):
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("Input error: "))
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn(marker, result.stderr)

    def malformed_fixture_cli(self, reference, setup=None):
        marker = "SYNTHETIC_PRIVATE_PATH"
        with tempfile.TemporaryDirectory(prefix=marker) as directory:
            root = Path(directory) / "inside"
            root.mkdir()
            suite = json.loads((ROOT / "examples/suite.json").read_text())
            suite["cases"] = suite["cases"][:1]
            suite["cases"][0]["fixture"] = reference
            if setup:
                setup(root)
            path = root / "suite.json"
            path.write_text(json.dumps(suite))
            self.assert_private_invalid(self.cli(str(path)), marker)

    def test_cli_fixture_nul(self):
        self.malformed_fixture_cli("SYNTHETIC_PRIVATE_PATH\u0000.json")

    def test_cli_fixture_loop(self):
        self.malformed_fixture_cli("f.json", lambda root: (root / "f.json").symlink_to("f.json"))

    def test_cli_fixture_relative_escape(self):
        self.malformed_fixture_cli("../SYNTHETIC_PRIVATE_PATH.json",
                                   lambda root: (root.parent / "SYNTHETIC_PRIVATE_PATH.json").write_text("{}"))

    def test_cli_fixture_symlink_escape(self):
        def setup(root):
            outside = root.parent / "SYNTHETIC_PRIVATE_PATH.json"
            outside.write_text("{}")
            (root / "f.json").symlink_to(outside)
        self.malformed_fixture_cli("f.json", setup)

    def test_cli_fixture_absolute(self):
        self.malformed_fixture_cli("/SYNTHETIC_PRIVATE_PATH.json")

    def test_cli_suite_loop(self):
        with tempfile.TemporaryDirectory(prefix="SYNTHETIC_PRIVATE_PATH") as directory:
            loop = Path(directory) / "suite.json"
            loop.symlink_to(loop.name)
            self.assert_private_invalid(self.cli(str(loop)), "SYNTHETIC_PRIVATE_PATH")

    def test_cli_suite_symlink_inside(self):
        with tempfile.TemporaryDirectory() as directory:
            link = Path(directory) / "suite.json"
            link.symlink_to(ROOT / "examples/suite.json")
            result = self.cli(str(link))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["decision"], "PASS")

    def test_cli_deep_nesting(self):
        marker = "SYNTHETIC_PRIVATE_PATH"
        with tempfile.TemporaryDirectory(prefix=marker) as directory:
            root = Path(directory)
            fixture = root / "fixture.json"
            suite_path = root / "suite.json"
            for depth, expected_code in ((50, 0), (850, 2)):
                # Generate JSON strings without recursing through json.dumps.
                nested = '{"x":' * depth + '0' + '}' * depth
                fixture.write_text('{"data":' + nested + '}')
                suite_path.write_text(
                    '{"version":1,"minimum_pass_percent":100,"cases":['
                    '{"id":"nested","kind":"http","required":true,"fixture":"fixture.json",'
                    '"checks":[{"path":"/data","op":"eq","value":' + nested + '}]}]}')
                result = self.cli(str(suite_path))
                if expected_code == 2:
                    self.assert_private_invalid(result, marker)
                    with self.assertRaises(InputError):
                        evaluate(suite_path)
                else:
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout)["decision"], "PASS")

    def test_cli_report_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            self.assertEqual(self.cli("examples/suite.json", "--report", str(path)).returncode, 0)
            previous = path.read_bytes()
            self.assertEqual(self.cli("examples/block.json", "--report", str(path)).returncode, 2)
            self.assertEqual(path.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
