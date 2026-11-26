import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/results"
CLI = ROOT / "skills/ios-verify/core/results.py"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.host = (FIXTURES / "host.xml").read_text()
        self.simulator = (FIXTURES / "simulator.json").read_text()
        self.run = {"revision": "example-revision", "diff": "example-diff", "artifacts": [
            {"format": "xunit", "path": "host.xml"},
            {"format": "xcresult-tests", "path": "simulator.json"},
        ]}
        self.expected = {"revision": "example-revision", "diff": "example-diff", "required": [
            {"format": "xunit", "id": "ExampleTests.LibraryTests/testHost"},
            {"format": "xcresult-tests", "id": "FixtureUITests/testVisible()"},
        ]}

    def check(self, error=None, tamper=False):
        for artifact, name, content in zip(self.run["artifacts"], ["host.xml", "simulator.json"], [self.host, self.simulator]):
            path = self.folder / name
            path.write_text(content)
            artifact["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            if tamper:
                path.write_text(content + " ")
        for name, data in [("run", self.run), ("expected", self.expected)]:
            (self.folder / f"{name}.json").write_text(json.dumps(data))
        result = subprocess.run(
            [sys.executable, "-B", str(CLI), str(self.folder / "expected.json"), str(self.folder / "run.json")],
            capture_output=True, text=True,
        )
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("2 mandatory cases passed", result.stdout)
        else:
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn(error, result.stderr)

    def test_both_layers_pass(self):
        self.check()

    def test_revision_and_diff_mismatch(self):
        for key in ("revision", "diff"):
            with self.subTest(key=key):
                self.run[key] = "different"
                self.check(error=f"{key} does not match")
                self.run[key] = self.expected[key]

    def test_hash_mismatch(self):
        self.check(error="digest does not match", tamper=True)

    def test_missing_case_and_zero_cases(self):
        self.host = self.host.replace("testHost", "testDifferent")
        self.check(error="missing mandatory case")
        self.host = "<testsuites/>"
        self.check(error="contains zero cases")

    def test_duplicate_host_and_simulator_cases(self):
        self.host = self.host.replace("</testsuite>", '<testcase classname="ExampleTests.LibraryTests" name="testHost"/></testsuite>')
        self.check(error="duplicate mandatory case")
        self.host = (FIXTURES / "host.xml").read_text()
        case = {"nodeType": "Test Case", "nodeIdentifier": "FixtureUITests/testVisible()", "result": "Passed"}
        self.simulator = json.dumps({"testNodes": [case, case]})
        self.check(error="duplicate mandatory case")

    def test_nonpass_outcomes(self):
        for outcome in ("Skipped", "Expected Failure", "Failed", "Unrecognized"):
            with self.subTest(outcome=outcome):
                self.simulator = (FIXTURES / "simulator.json").read_text().replace("Passed", outcome)
                self.check(error=f"did not pass ({outcome})")
        self.simulator = (FIXTURES / "simulator.json").read_text()
        for tag in ("failure", "error", "skipped"):
            with self.subTest(tag=tag):
                self.host = (FIXTURES / "host.xml").read_text().replace('name="testHost"/>', f'name="testHost"><{tag}/></testcase>')
                self.check(error=f"did not pass ({tag})")

    def test_xunit_explicit_nonpass_status_is_not_passed(self):
        self.host = self.host.replace('name="testHost"', 'name="testHost" status="notrun"')
        self.check(error="did not pass (notrun)")

    def test_unknown_child_cannot_announce_pass(self):
        self.host = self.host.replace('name="testHost"/>', 'name="testHost"><Passed/></testcase>')
        self.check(error="did not pass (unsupported Passed)")

    def test_artifact_path_cannot_escape_run_directory(self):
        self.run["artifacts"][0]["path"] = "../host.xml"
        self.check(error="invalid or duplicate artifact path")
