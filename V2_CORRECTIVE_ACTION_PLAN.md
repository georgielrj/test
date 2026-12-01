# V2 corrective-action plan

V2 preserves the V1 engineering baseline and existing acceptance limits. It adds an evidence-led route for resolving the 14 V1 blocked checks.

## Baseline

The saved V1 audit recorded 43/43 automated tests passing, 208 PASS, 0 FAIL, 14 BLOCKED and 0 ERROR. The December 1 hosted run passed its test-system job but stopped before engineering checks because Ubuntu 24.04 could not install the FreeCAD APT package. V2 replaces that unavailable package with a pinned Conda-forge FreeCAD environment. Its first Conda run installed FreeCAD but selected the wrong Python interpreter; the workflow now calls the interpreter explicitly inside the named environment.

## Corrective-action sequence

1. **Verify purchased parts:** record actual beam lot certificate, finished length, both-end internal flats/corners and current supplier quotes.
2. **Correct fit:** select coupons from actual measurements; change core/ribs only from those measurements; regenerate CAD/STEP/STL and dependent analyses.
3. **Qualify printing and fit:** approve insertion/retention limits before testing; record filament lot, storage, printer, orientation, settings, specimen results, force readings and inspections.
4. **Verify mounting:** confirm actual wall substrate and anchor approval; measure all four sleeve projections and fixture stack; redesign if wall differs from concrete assumption.
5. **Qualify assembly:** approve the 30 N proof protocol before testing; separately qualify sustained loading and PETG environmental exposure.
6. **Review evidence:** every physical PASS requires actual observations, pre-approved criteria, operator/date, evidence files and matching hashes.

## Rules

- Software PASS means only that the specific software check ran and its input met its criterion.
- Physical checks remain BLOCKED until genuine measurements and approved criteria exist.
- A claimed PASS without operator/date/measurements/approved criteria/hash-verified evidence is an ERROR.
- Existing limits are preserved: beam length 399.5–400.5 mm; each sleeve projection >=0.1 mm; fixture stack <=10 mm; proof load >=30 N.
- Insertion/retention and environmental acceptance limits are not invented; a competent reviewer must approve them before testing.
- V1 remains unchanged. Geometry/material changes and dependent CAD/FEM/report outputs belong in V2.

All 14 gates start BLOCKED because no genuine V2 physical records have been supplied. This is deliberate, not a failed unit test.
