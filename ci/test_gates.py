import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gates import evaluate, run


def report(scan):
    if scan == "bandit":
        return {"errors": [], "metrics": {"_totals": {"loc": 1}}, "results": []}
    if scan == "iac":
        rows = [{"Target": "default.Dockerfile", "Type": "dockerfile",
                 "MisconfSummary": {"Successes": 1, "Failures": 0}}]
    else:
        targets = (("uv.lock", "uv"), ("package-lock.json", "npm")) if scan == "sca" else (
            ("debian", "debian"), ("Python", "python-pkg"))
        rows = [{"Target": name, "Type": kind, "Packages": [{"Name": "exemplo"}]} for name, kind in targets]
    return {"SchemaVersion": 2, "Results": rows}


class GateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.reports = Path(temp.name)
        for scan in ("bandit", "sca", "iac", "image"):
            (self.reports / f"{scan}.json").write_text(json.dumps(report(scan)), encoding="utf-8")

    def aggregate(self):
        with redirect_stdout(io.StringIO()):
            return run(self.reports)

    def test_complete_clean_run_passes(self):
        self.assertEqual(self.aggregate(), 0)

    def test_bandit_confidence_and_severity(self):
        for severity, confidence, expected in (("HIGH", "MEDIUM", 1), ("HIGH", "HIGH", 1),
                                              ("HIGH", "LOW", 0), ("MEDIUM", "HIGH", 0)):
            with self.subTest(severity=severity, confidence=confidence):
                data = report("bandit")
                data["results"].append({"issue_severity": severity, "issue_confidence": confidence})
                self.assertEqual(evaluate("bandit", data)["bloqueantes"], expected)

    def test_vulnerability_threshold_blocks_release(self):
        data = report("sca")
        data["Results"][0]["Vulnerabilities"] = [{"Severity": s} for s in ("MEDIUM", "HIGH", "CRITICAL")]
        (self.reports / "sca.json").write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.aggregate(), 1)
        summary = json.loads((self.reports / "gates.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["controlos"]["sca"]["bloqueantes"], 2)

    def test_iac_only_counts_failed_checks(self):
        data = report("iac")
        row = data["Results"][0]
        row["MisconfSummary"]["Failures"] = 1
        row["Misconfigurations"] = [{"Severity": "HIGH", "Status": "PASS"}, {"Severity": "HIGH", "Status": "FAIL"}]
        self.assertEqual(evaluate("iac", data)["bloqueantes"], 1)

    def test_missing_image_is_not_a_pass(self):
        (self.reports / "image.json").unlink()
        self.assertEqual(self.aggregate(), 2)

    def test_corrupt_json_is_not_a_pass(self):
        (self.reports / "sca.json").write_text("{", encoding="utf-8")
        self.assertEqual(self.aggregate(), 2)

    def test_incomplete_coverage_is_an_error(self):
        for scan in ("sca", "image", "iac"):
            with self.subTest(scan=scan):
                data = report(scan)
                data["Results"].pop()
                with self.assertRaises(ValueError):
                    evaluate(scan, data)

    def test_bandit_error_is_not_a_pass(self):
        data = report("bandit")
        data["errors"] = [{"reason": "ficheiro ilegível"}]
        with self.assertRaises(ValueError):
            evaluate("bandit", data)

    def test_unknown_value_is_an_error(self):
        data = report("image")
        data["Results"][0]["Vulnerabilities"] = [{"Severity": "?"}]
        with self.assertRaises(ValueError):
            evaluate("image", data)


if __name__ == "__main__":
    unittest.main()
