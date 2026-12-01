"""Positive and negative evidence controls for V2 physical qualification."""
import hashlib,importlib.util,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
spec=importlib.util.spec_from_file_location("qualification_checker",ROOT/"scripts/check_qualification.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def gate(i="physical:beam_length_mm"):return {"id":i,"requirements":["R05"],"issue":"Missing evidence.","corrective_actions":["Measure and retain evidence."],"pass_condition":"Approved criterion.","required_evidence":["test.txt"]}
def valid(p,obs=None,criteria=None):return {"status":"PASS","operator":"Qualified operator","date":"2026-12-01","observations":obs or {"length_mm":400.0},"acceptance_criteria":criteria or {"protocol_id":"P1","approved_by":"Reviewer","criteria_summary":"Approved"},"evidence_files":["test.txt"],"evidence_sha256":{"test.txt":hashlib.sha256(p.read_bytes()).hexdigest()}}
class QualificationRecordTests(unittest.TestCase):
    def test_missing_record_blocked(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(m.evaluate_gate(d,gate(),None)["status"],"BLOCKED")
    def test_unknown_status_error(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(m.evaluate_gate(d,gate(),{"status":"DONE"})["status"],"ERROR")
    def test_no_operator_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");v=valid(p);v["operator"]=None;self.assertEqual(m.evaluate_gate(d,gate(),v)["status"],"ERROR")
    def test_no_approved_criteria_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");v=valid(p);v["acceptance_criteria"]={};self.assertEqual(m.evaluate_gate(d,gate(),v)["status"],"ERROR")
    def test_missing_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            v={"status":"PASS","operator":"Op","date":"2026-12-01","observations":{"length_mm":400},"acceptance_criteria":{"protocol_id":"P1","approved_by":"Reviewer","criteria_summary":"Length"},"evidence_files":["absent.txt"],"evidence_sha256":{"absent.txt":"0"*64}}
            self.assertEqual(m.evaluate_gate(d,gate(),v)["status"],"ERROR")
    def test_changed_evidence_hash_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("old");v=valid(p);p.write_text("new");self.assertEqual(m.evaluate_gate(d,gate(),v)["status"],"ERROR")
    def test_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");v=valid(p);v["evidence_files"]=["../test.txt"];v["evidence_sha256"]={"../test.txt":hashlib.sha256(p.read_bytes()).hexdigest()};self.assertEqual(m.evaluate_gate(d,gate(),v)["status"],"ERROR")
    def test_beam_outside_tolerance_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");r=m.evaluate_gate(d,gate(),valid(p,{"length_mm":401}));self.assertEqual(r["status"],"FAIL");self.assertIn("outside",r["message"])
    def test_beam_inside_tolerance_passes_record_audit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");self.assertEqual(m.evaluate_gate(d,gate(),valid(p,{"length_mm":400.2}))["status"],"PASS")
    def test_four_sleeves_required(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");self.assertEqual(m.evaluate_gate(d,gate("physical:sleeve_projection_all_four_mm"),valid(p,{"projection_mm":[0.2,0.2,0.2],"fixture_stack_mm":9.9}))["status"],"ERROR")
    def test_projection_below_minimum_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");r=m.evaluate_gate(d,gate("physical:sleeve_projection_all_four_mm"),valid(p,{"projection_mm":[0.2,0.2,0.05,0.2],"fixture_stack_mm":9.9}));self.assertEqual(r["status"],"FAIL");self.assertIn("0.1",r["message"])
    def test_fixture_stack_over_ten_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");self.assertEqual(m.evaluate_gate(d,gate("physical:sleeve_projection_all_four_mm"),valid(p,{"projection_mm":[0.2]*4,"fixture_stack_mm":10.2}))["status"],"FAIL")
    def test_proof_below_30_newtons_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");self.assertEqual(m.evaluate_gate(d,gate("physical:assembly_30N_proof_test"),valid(p,{"maximum_proof_load_N":29.9}))["status"],"FAIL")
    def test_proof_at_30_newtons_passes_record_audit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("x");self.assertEqual(m.evaluate_gate(d,gate("physical:assembly_30N_proof_test"),valid(p,{"maximum_proof_load_N":30}))["status"],"PASS")
    def test_recorded_failure_is_not_relabelled(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(m.evaluate_gate(d,gate(),{"status":"FAIL","note":"Outside criteria"})["status"],"FAIL")
if __name__=="__main__":unittest.main()
