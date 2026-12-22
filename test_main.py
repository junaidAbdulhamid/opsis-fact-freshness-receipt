import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def fact(rev=1, value="Oak Room", fact_id="venue"):
    return {"fact_id": fact_id, "revision": rev, "value": value}


def claim(rev=1, value="Oak Room", fact_id="venue", claim_id="c1"):
    return {**fact(rev, value, fact_id), "claim_id": claim_id}


class CliTests(unittest.TestCase):
    def cli(self, facts, claims, raw=None):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "fixture.json"
            path.write_text(raw if raw is not None else json.dumps({"facts": facts, "claims": claims}))
            result = subprocess.run([sys.executable, str(ROOT / "main.py"), str(path)],
                                    capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout), result.stdout

    def test_demo(self):
        result = subprocess.run([sys.executable, str(ROOT / "main.py"), str(ROOT / "demo.json")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["counts"],
                         {"pass": 1, "stale": 1, "conflict": 1, "missing": 1, "value_mismatch": 0})

    def test_current_exact(self):
        code, output, _ = self.cli([fact()], [claim()])
        self.assertEqual((code, output["verdict"]), (0, "PASS"))

    def test_stale_even_same_value(self):
        code, output, _ = self.cli([fact(), fact(2)], [claim()])
        self.assertEqual((code, output["claims"][0]["status"]), (1, "stale"))

    def test_missing_current_or_revision(self):
        for facts, claims in [([], [claim()]), ([fact()], [claim(2)]),
                              ([fact(2)], [claim(1)])]:
            with self.subTest(facts=facts):
                code, output, _ = self.cli(facts, claims)
                self.assertEqual((code, output["claims"][0]["status"]), (1, "missing"))

    def test_conflicting_latest(self):
        code, output, _ = self.cli([fact(), fact(2, "Pine"), fact(2, "Birch")], [claim()])
        self.assertEqual((code, output["claims"][0]["status"]), (1, "conflict"))
        self.assertEqual(output["claims"][0]["effective_values"], ["Birch", "Pine"])

    def test_conflicting_referenced_revision(self):
        code, output, _ = self.cli([fact(), fact(1, "Pine"), fact(2)], [claim()])
        self.assertEqual((code, output["claims"][0]["status"]), (1, "conflict"))
        self.assertEqual(self.cli([fact(), fact(1, "Pine"), fact(2)], [claim(2)])[0], 0)

    def test_value_mismatch(self):
        code, output, _ = self.cli([fact()], [claim(value="Pine")])
        self.assertEqual((code, output["claims"][0]["status"]), (1, "value_mismatch"))

    def test_empty_claims(self):
        code, output, _ = self.cli([], [])
        self.assertEqual((code, output["reason"]), (1, "no claims supplied"))

    def test_shuffle(self):
        data = json.loads((ROOT / "demo.json").read_text())
        a = self.cli(data["facts"], data["claims"])
        b = self.cli(data["facts"][::-1], data["claims"][::-1])
        self.assertEqual(a, b)

    def test_duplicates(self):
        for facts, claims in [([fact(), fact()], [claim()]),
                              ([fact()], [claim(), claim(value="Pine")])]:
            self.assertEqual(self.cli(facts, claims)[0], 2)

    def test_invalid_fields(self):
        for bad in (True, 0, 1.0, -1, "1"):
            self.assertEqual(self.cli([fact(bad)], [claim()])[0], 2)
        for bad in ("", " ", " Oak Room", 8, None):
            self.assertEqual(self.cli([fact()], [claim(value=bad)])[0], 2)

    def test_invalid_json_shape(self):
        for raw in ('{"facts":[],"claims":[],"facts":[]}', '{"facts":[]}', '[]', '{"facts":NaN,"claims":[]}', '{'):
            self.assertEqual(self.cli([], [], raw=raw)[0], 2)


if __name__ == "__main__":
    unittest.main()
