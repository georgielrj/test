# V2 test matrix

## Regression suite

All three V1 modules remain unchanged: 21 calculation/mechanics tests, 13 CI fault-injection tests, and 9 CadQuery/Open CASCADE geometry tests. V1's saved baseline is 43/43 passing.

## New controls

- `tests/test_qualification_plan.py`: 12 tests for the 14-gate action plan, unique IDs, register consistency, corrective steps, pass conditions, evidence requirements, unchanged numeric limits and prevention of simulation substitution.
- `tests/test_qualification_records.py`: 15 positive/negative controls for missing records, unsupported PASS claims, missing/changed evidence, unsafe paths, beam length, four sleeve projections, fixture stack and 30 N proof level.

Total target: 70 automated tests. The two geometry gates remain in the independent V1 fit checker; V2 links them to the physical qualification report and audits the other 12 records.

## CI order

1. Install/test software dependencies.
2. Run all unit and negative-control tests.
3. Validate native FreeCAD files.
4. Recalculate analytical screens.
5. Run independent STEP geometric-fit checks.
6. Audit V2 qualification records; missing real evidence remains BLOCKED.
7. Audit FEM, artifacts, supplier evidence, BOM, report and requirement mapping.
8. Save logs and actionable feedback after successes and failures.

PASS = criterion met; FAIL = measured criterion not met; BLOCKED = real evidence or pre-approved criterion unavailable; ERROR = execution failure or incomplete/inconsistent PASS record.
