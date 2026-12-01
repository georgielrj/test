"""V2 corrective-action plan completeness tests."""
import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=json.loads((ROOT/"config/qualification_plan_v2.json").read_text());R=json.loads((ROOT/"config/physical_acceptance_v2.json").read_text())
class QualificationPlanTests(unittest.TestCase):
    def test_fourteen_gates(self):self.assertEqual(len(P["gates"]),14)
    def test_unique_ids(self):
        ids=[g["id"] for g in P["gates"]];self.assertEqual(len(ids),len(set(ids)))
    def test_register_matches_plan(self):self.assertEqual({g["id"] for g in P["gates"]},set(R["records"]))
    def test_every_gate_has_actions(self):
        for g in P["gates"]:
            with self.subTest(gate=g["id"]):self.assertGreaterEqual(len(g["corrective_actions"]),2)
    def test_every_gate_has_criteria_and_evidence(self):
        for g in P["gates"]:
            with self.subTest(gate=g["id"]):self.assertTrue(g["pass_condition"]);self.assertGreaterEqual(len(g["required_evidence"]),2)
    def test_manual_verification_is_required(self):self.assertTrue(all(g["human_physical_verification"] for g in P["gates"]))
    def test_no_record_is_preapproved(self):
        self.assertTrue(all(v is None for v in R["records"].values()));self.assertIsNone(R["operator"]);self.assertIsNone(R["test_date"])
    def test_original_numeric_limits_are_preserved(self):
        c=json.loads((ROOT/"config/design.json").read_text());self.assertEqual(c["anchors"]["minimum_sleeve_projection_mm"],0.1);self.assertEqual(c["anchors"]["max_fixture_mm"],10)
        self.assertIn("399.5–400.5 mm",next(g for g in P["gates"] if g["id"]=="physical:beam_length_mm")["pass_condition"])
    def test_proof_level_is_preserved(self):self.assertIn("30 N",next(g for g in P["gates"] if g["id"]=="physical:assembly_30N_proof_test")["pass_condition"])
    def test_press_fit_limits_must_be_approved(self):self.assertIn("pre-approved",next(g for g in P["gates"] if g["id"]=="fit:physical_press_fit")["pass_condition"])
    def test_environmental_limits_need_protocol(self):self.assertIn("pre-approved",next(g for g in P["gates"] if g["id"]=="physical:sustained_load_environment")["pass_condition"])
    def test_simulation_cannot_replace_physical_test(self):self.assertIn("No physical gate may pass on simulation",P["policy"])
    def test_freecad_environment_is_pinned(self):
        w=(ROOT/".github/workflows/ci.yml").read_text();e=(ROOT/".github/freecad-environment.yml").read_text()
        self.assertIn("micromamba run -n freecad-runtime",w);self.assertIn("freecad=1.1.3",e);self.assertNotIn("apt-get install -y freecad",w)
if __name__=="__main__":unittest.main()
