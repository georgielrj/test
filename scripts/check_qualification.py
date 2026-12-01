#!/usr/bin/env python3
"""Audit V2 physical records without converting missing evidence into PASS."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ci_support import check,project_path,sha256
ROOT=Path(__file__).resolve().parents[1]
GEOMETRY_IDS={"fit:catalogue_tolerance_qualification","fit:physical_press_fit"}
def evaluate_gate(root,gate,raw):
    req=gate["requirements"];action=" ".join(gate["corrective_actions"])
    if raw is None:return check(gate["id"],req,"BLOCKED",gate["issue"],category="physical",criterion=gate["pass_condition"],next_action=action,evidence=gate["required_evidence"])
    if not isinstance(raw,dict) or raw.get("status") not in {"PASS","FAIL","BLOCKED","ERROR"}:return check(gate["id"],req,"ERROR","Malformed record or unknown status.",category="physical",criterion=gate["pass_condition"],next_action="Restore V2 record structure and rerun the audit.")
    if raw["status"]!="PASS":return check(gate["id"],req,raw["status"],raw.get("note",gate["issue"]),category="physical",observed=raw.get("observations"),criterion=gate["pass_condition"],next_action=raw.get("next_action") or action,evidence=raw.get("evidence_files",gate["required_evidence"]))
    problems=[];failures=[]
    for k in ("operator","date"):
        if not raw.get(k):problems.append("missing "+k)
    obs=raw.get("observations")
    if not isinstance(obs,dict) or not obs:problems.append("missing observations");obs={}
    criteria=raw.get("acceptance_criteria")
    if not isinstance(criteria,dict) or not all(criteria.get(k) for k in ("protocol_id","approved_by","criteria_summary")):problems.append("missing pre-approved criteria")
    files=raw.get("evidence_files");hashes=raw.get("evidence_sha256")
    if not isinstance(files,list) or not files:problems.append("missing evidence files")
    elif not isinstance(hashes,dict):problems.append("missing evidence hash index")
    else:
        for name in files:
            try:
                p=project_path(root,name)
                if not p.is_file() or p.stat().st_size==0:problems.append("missing/empty evidence "+name)
                elif hashes.get(name)!=sha256(p):problems.append("incorrect evidence hash "+name)
            except (OSError,ValueError) as exc:problems.append(str(exc))
    def num(x):return isinstance(x,(int,float)) and not isinstance(x,bool)
    gid=gate["id"]
    if gid=="physical:beam_length_mm":
        if not num(obs.get("length_mm")):problems.append("actual length missing")
        elif not 399.5<=obs["length_mm"]<=400.5:failures.append("beam length outside 399.5–400.5 mm")
    if gid=="physical:sleeve_projection_all_four_mm":
        vals=obs.get("projection_mm")
        if not isinstance(vals,list) or len(vals)!=4:problems.append("four sleeve projections required")
        elif any(not num(v) for v in vals):problems.append("projection must be numeric")
        elif any(v<0.1 for v in vals):failures.append("each projection must be at least 0.1 mm")
        stack=obs.get("fixture_stack_mm")
        if not num(stack):problems.append("fixture stack measurement missing")
        elif stack>10:failures.append("fixture stack exceeds 10 mm")
    if gid=="physical:assembly_30N_proof_test":
        load=obs.get("maximum_proof_load_N")
        if not num(load):problems.append("measured proof load missing")
        elif load<30:failures.append("proof load below 30 N")
    if gid=="physical:tube_openings_both_ends_mm":
        for side in ("left","right"):
            d=obs.get(side)
            if not isinstance(d,dict) or not all(num(d.get(k)) and d[k]>0 for k in ("flat_y_mm","flat_z_mm","corner_clearance_mm")):problems.append("both-end flats/corners missing: "+side)
    if gid=="physical:beam_lot_certificate":
        for k in ("alloy","temper","standard","lot_id","supplier"):
            if not obs.get(k):problems.append("certificate missing "+k)
        if obs.get("alloy") and obs["alloy"]!="6061":failures.append("alloy mismatch")
        if obs.get("temper") and obs["temper"]!="T6":failures.append("temper mismatch")
        if obs.get("standard") and obs["standard"]!="ASTM B221":failures.append("standard mismatch")
    if gid=="fit:physical_press_fit":
        lim=criteria if isinstance(criteria,dict) else {}
        for k in ("maximum_insertion_force_N","minimum_retention_force_N"):
            if not num(lim.get(k)):problems.append("approved force limit missing "+k)
        for k in ("insertion_force_N","retention_force_N"):
            if not num(obs.get(k)):problems.append("measured force missing "+k)
        if num(obs.get("insertion_force_N")) and num(lim.get("maximum_insertion_force_N")) and obs["insertion_force_N"]>lim["maximum_insertion_force_N"]:failures.append("insertion force exceeds limit")
        if num(obs.get("retention_force_N")) and num(lim.get("minimum_retention_force_N")) and obs["retention_force_N"]<lim["minimum_retention_force_N"]:failures.append("retention force below limit")
    if gid=="physical:selected_fit_coupon":
        for k in ("coupon_id","measured_envelope_mm","tested_both_ends","fit_outcome"):
            if k not in obs:problems.append("coupon record missing "+k)
        if obs.get("tested_both_ends") is False or obs.get("fit_outcome") not in (None,"PASS"):failures.append("coupon did not pass both-end fit")
    if gid=="physical:printed_process_and_material":
        for k in ("material","material_lot","printer","orientation","layer_height_mm","nozzle_temperature_C","bed_temperature_C","infill_percent","specimen_test_result"):
            if k not in obs:problems.append("print record missing "+k)
        if obs.get("specimen_test_result") and obs["specimen_test_result"]!="PASS":failures.append("print specimen failed")
    if gid=="physical:actual_wall_and_anchor_installation":
        for k in ("substrate","wall_thickness_mm","anchor_id","approval_id","embedment_mm","edge_distance_mm","drill_depth_mm","installation_torque_Nm","manufacturer_instructions_followed"):
            if k not in obs:problems.append("anchor record missing "+k)
        if obs.get("manufacturer_instructions_followed") is False:failures.append("manufacturer installation instructions not followed")
    if gid=="physical:sustained_load_environment":
        for k in ("test_duration_hours","temperature_C","relative_humidity_percent","service_load_N","maximum_displacement_mm","retention_result","maximum_displacement_limit_mm"):
            if k not in obs:problems.append("environmental record missing "+k)
        if obs.get("retention_result") and obs["retention_result"]!="PASS":failures.append("sustained retention criterion failed")
        if num(obs.get("maximum_displacement_mm")) and num(obs.get("maximum_displacement_limit_mm")) and obs["maximum_displacement_mm"]>obs["maximum_displacement_limit_mm"]:failures.append("displacement exceeds limit")
    if gid=="physical:current_procurement_quotes":
        qs=obs.get("quotes")
        if not isinstance(qs,list):problems.append("itemized current quotes missing")
        else:
            expected={"23437","IDS 3449 / IDF 17558","564572","HPS-18-6.4-8-EN1A","HYW-M6-30-A2"}
            seen={str(q.get("part_number")) for q in qs if isinstance(q,dict)}
            for part in sorted(expected-seen):problems.append("current quote missing "+part)
            for q in qs:
                if not isinstance(q,dict) or not all(q.get(k) is not None for k in ("part_number","supplier","quote_date","currency","unit_price","purchase_quantity","purchase_url")):problems.append("quote missing supplier/date/currency/price/quantity/URL")
    if problems or failures:
        issues=problems+failures;status="ERROR" if problems else "FAIL"
        return check(gid,req,status,"A PASS was claimed but audit found: "+"; ".join(issues),category="physical",observed={"observations":obs,"issues":issues},criterion=gate["pass_condition"],next_action="Correct the record, retain original evidence and repeat review.",evidence=files if isinstance(files,list) else [])
    return check(gid,req,"PASS","Actual observations, approved criteria, operator/date and hash-verified evidence are present.",category="physical",observed=obs,criterion=gate["pass_condition"],next_action="",evidence=files)
def run(root):
    root=Path(root).resolve();plan=json.loads((root/"config/qualification_plan_v2.json").read_text());doc=json.loads((root/"config/physical_acceptance_v2.json").read_text());records=doc.get("records");gates=plan.get("gates")
    if not isinstance(records,dict) or not isinstance(gates,list) or not gates:raise ValueError("V2 plan or register missing")
    ids={g["id"] for g in gates}
    if len(ids)!=len(gates) or ids!=set(records):raise ValueError("Plan and register IDs do not match")
    gp=root/"results/geometric_fit.json"
    if not gp.is_file():raise ValueError("Independent geometric fit stage must run first")
    geo=json.loads(gp.read_text());gc={c.get("id"):c for c in geo.get("checks",[])};linked=GEOMETRY_IDS.issubset(gc)
    checks=[check("geometry_gate_linkage",["R15"],"PASS" if linked else "ERROR","Both geometry blockers are covered by independent CadQuery/Open CASCADE stage.",observed={k:gc.get(k,{}).get("status") for k in sorted(GEOMETRY_IDS)},criterion="Both geometry blocker IDs are present.",next_action="" if linked else "Restore geometry blocker checks and rerun.",evidence=["results/geometric_fit.json"])]
    physical=[g for g in gates if g["id"] not in GEOMETRY_IDS and g["id"]!="physical:provenance"]
    checks.extend(evaluate_gate(root,g,records.get(g["id"])) for g in physical)
    pg=next(g for g in gates if g["id"]=="physical:provenance");provenance=evaluate_gate(root,pg,records.get("physical:provenance"));by_id={c["id"]:c for c in checks}
    if provenance["status"]=="PASS" and any(by_id[g["id"]]["status"]!="PASS" for g in physical):
        provenance=check("physical:provenance",pg["requirements"],"BLOCKED","Provenance cannot pass until all other physical gates pass.",category="physical",criterion=pg["pass_condition"],next_action="Complete/review every physical gate, then finalize the operator/date and evidence index.",evidence=pg["required_evidence"])
    checks.append(provenance)
    counts={s:sum(c["status"]==s for c in checks) for s in ("PASS","FAIL","BLOCKED","ERROR")}
    inputs=["config/design.json","config/qualification_plan_v2.json","config/physical_acceptance_v2.json","scripts/check_qualification.py"]
    data={"schema":"beam-wall-mount-qualification-results-v2","version":"v2","execution_complete":True,"checks":checks,"summary":counts,"input_hashes":{p:sha256(root/p) for p in inputs},"artifact_hashes":{"results/geometric_fit.json":sha256(gp)}}
    (root/"results").mkdir(exist_ok=True);(root/"results/qualification_v2.json").write_text(json.dumps(data,indent=2)+"\n")
    print(json.dumps({"qualification_v2":counts,"execution_complete":True},indent=2))
    return 3 if counts["ERROR"] else (1 if counts["FAIL"] else (2 if counts["BLOCKED"] else 0))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=ROOT);a=p.parse_args();raise SystemExit(run(a.root))
if __name__=="__main__":main()
