import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("capture_provenance", ROOT/"scripts/capture_provenance.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class ProvenanceTests(unittest.TestCase):
    def test_bom_does_not_claim_runtime_dependencies(self):
        record=m.bom([{"name":"pip","version":"26.3.1","role":"build-tool","license":"MIT"}],
            {"sha256":"0"*64}, [{"parent":"pip","components":[{"name":"demo","version":"1","license_review":"pending"}]}])
        self.assertEqual(record["dependencies"], [{"ref":"application:wheywitness@0.1.0","dependsOn":[]}])
        refs=[c["bom-ref"] for c in record["components"]]
        self.assertEqual(len(refs),len(set(refs)))
        self.assertIn("vendored:pip:demo@1",refs)
    def test_lock_exact_two_reviewed_wheels(self):
        lock=(ROOT/"provenance/ci-lock.txt").read_text()
        self.assertEqual(lock.count("--hash=sha256:"),2)
        self.assertIn("pip==26.3.1",lock)
        self.assertIn("setuptools==84.2.1",lock)
        self.assertNotIn("PyYAML",lock)
    def test_workflow_bounded_replay(self):
        workflow=(ROOT/".github/workflows/ci.yml").read_text()
        for marker in ("--require-hashes","cmp ","--no-build-isolation","--profile ci","pip check","cd \"$RUNNER_TEMP\"","wheywitness --help"):
            self.assertIn(marker,workflow)
        self.assertEqual(set(m.ACTION_PINS), {"actions/checkout", "actions/setup-python"})
        self.assertNotIn("actions/upload-artifact", workflow)
        for marker in ("cat evidence.json", "cat builder-eval.json", "cat \"$RUNNER_TEMP/provenance/observed-ci.json\"", "cat \"$RUNNER_TEMP/provenance/bom.cdx.json\""):
            self.assertIn(marker, workflow)
    def test_archive_allowlist_rejects_extra_missing_duplicate(self):
        entries=sorted(m.OWN_WHEEL_ENTRIES)
        m.validate_wheel_names(entries)
        for wrong in (entries+["wheywitness/extra.py"],entries[:-1],entries+[entries[0]],entries+["other.dist-info/METADATA"]):
            with self.assertRaises(ValueError):m.validate_wheel_names(wrong)
