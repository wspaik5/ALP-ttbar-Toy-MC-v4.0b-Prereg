# ALP-ttbar Toy MC v4.0b — Pre-Registration

**FCC-ee-Motivated Material-Budget Scan (X/X0 × 1, 0.5, 0.25, 0.1) of the Two-Stage Discriminator in the Simplified LHCb VELO Geometry**

- DOI: [10.5281/zenodo.25147235](https://doi.org/10.5281/zenodo.25147235)
- Predecessor: v4.0 post-registration, [10.5281/zenodo.25116853](https://doi.org/10.5281/zenodo.25116853)
- Date: 2026-12-13
- Author: Won Shik Paik (Independent Researcher, Auckland, New Zealand)

A toy Monte Carlo study (displaced ALP → e⁺e⁻ in tt̄), not a detector simulation. v4.0b is a short detour inserted before v4.1; the plan of the v4.0 post-registration is unchanged (v4.1: position-only vs full tag vs two-stage at fixed VELO layout; v4.2: VELO-like detector response).

## Why v4.0b

v4.0 (verdict SUPPORTED) ran the two-stage scheme (a position-based pre-selection λ_pos ≥ t1 keeping a fraction ε* of the signal, then the full material tag on the survivors) in a simplified Run 3 LHCb VELO geometry. At ε* = 0.97 with a held-out threshold the cost was +0.46% and the retention 97.03%, but f_fit = 0.829: 83% of the conversion candidates still went to the full fit (arm M, x = 0).

Vertex detectors studied for FCC-ee aim at about 0.25% X/X0 per layer (IDEA vertex detector) and below 0.1% for bent wafer-scale sensors, against 0.96% for a VELO module. v4.0b keeps the 17 MeV ALP, the v4.0 VELO layout and every response rule, and multiplies the material of all 13 bands by s:

| Configuration | s | Changes |
|---|---|---|
| A1 (= B1) | 1 | none (v4.0 VELO) |
| A0.5, A0.25, A0.1 | 0.5, 0.25, 0.1 | conversion probability only |
| B0.5, B0.25, B0.1 | 0.5, 0.25, 0.1 | conversion probability and multiple-scattering term × √s |

s ≈ 0.25 and 0.1 correspond to the FCC-ee-motivated material budgets; s = 0.5 is an intermediate point. Only the material budget is borrowed from FCC-ee: the layout, field, radii and event model are those of the toy.

**What the scale changes.** In arm A the tag's conversion density divides each band's X/X0 by the sum, so λ_pos and the full tag are unchanged (identical in floating point); the signal sample and the stage-1 thresholds are identical at every s; only the number of conversions changes (yield ratio 0.502, 0.251, 0.101 analytically). In arm B the multiple-scattering term (1.0 × 10⁻³ rad·GeV) is multiplied by √s; it enters the track-direction resolution, hence the vertex z resolution, pair mass and Δχ²_T, of both signal and conversions.

## Reported counts

Per seed and configuration: **N_conv** (MC count of base conversion candidates) and its weighted yield **W_conv**, **N_fit = f_fit · N_conv** (candidates sent to the full fit, every budget and threshold mode), and **f_fit**. N_fit(s)/N_fit(1) = [N_conv ratio] × [f_fit ratio]: the first factor is the "fewer candidates" effect, the second the "better pre-selection" effect.

## Design

- **Evaluation seeds:** i = 350–399 (new); **calibration seeds** j = i + 50 = 400–449 (new); the same seeds for all seven configurations.
- **G0 closure seeds:** the original v4.0 seeds 250–299 (calibration 300–349), used only for reproduction.
- **Budgets:** ε* ∈ {0.98, 0.97, 0.965}, in-sample and held-out. Arms T, M, M0; overlay x ∈ {0, 25, 50, 100, 200, 400}.
- **Worker processes:** `spawn`; every task sets geometry and MS term inside the worker and verifies both exactly before and after the seed; a mismatch writes `v40b_state_failure.json` and stops (exit code 2).

## No pilot

Seeds 350–449 have not been run. No scaled configuration has been run except in the smoke test on unregistered seed 0 (calibration seed 1), which prints PASS/FAIL only. Predictions rest on the published v4.0 results and on `analytic_expectations_v40b.py`.

## Gates and predictions

ρ = UL_2s/UL_full; superscript ho = held-out threshold. Arm M, x = 0, means over seeds 350–399 unless stated.

| ID | Tier | Criterion |
|---|---|---|
| G0 | Gate | Configuration A1 through the v4.0b worker path on seeds 250–299 reproduces all 900 published v4.0 VELO rows: values relative 1e-9; thresholds and flags exactly; NaN/missing fails; every (seed, arm, x) exactly once and calibration seed j = i + 50 in every seed record and row; worker state = v4.0 VELO state with unchanged MS term. On failure: exit 2, no seed 350–449 run |
| G1 | Gate | Per configuration: v4.0 G1 checks, plus every (seed, arm, x) exactly once with j = i + 50, worker configuration and MS term exact, N_conv > 0, N_fit = f_fit · N_conv |
| G2 | Gate | ≤ 5% of seeds with the two-stage optimum at λ = 100 and B > 0, every configuration, arm, x, ε*, threshold mode |
| C1 | Core | \|f_fit^ho(A0.1) − f_fit^ho(A1)\| < 0.02 at ε* = 0.97 |
| C2 | Core | ρ^ho(0.97) < 1.01 in all seven configurations |
| C3 | Core | mean B_full(A0.1) < mean B_full(A1) |
| C4 | Core | \|f_fit^ho(Bs) − f_fit^ho(As)\| < 0.02 at 0.97 for every s ∈ {0.5, 0.25, 0.1} (pre-set equivalence margin) |
| S1 | Secondary | mean N_fit^ho(A0.1) < mean N_fit^ho(A0.5) < mean N_fit^ho(A1) at 0.97 |
| S2 | Secondary | ε1^ho(0.97) ≥ 0.965 in all seven configurations |
| S3 | Secondary | \|f_fit^ho(A1) − 0.8294\| < 0.02 (A1 replicates v4.0) |
| S4 | Secondary | \|ρ^ho(Bs) − ρ^ho(As)\| < 0.002 at 0.97, every s |
| S5 | Secondary | 0.09 < mean W_conv(A0.1) / mean W_conv(A1) < 0.11 |
| S6 | Secondary | ρ^ho(A0.1, 0.98) < 1.005 |
| D1 | Diagnostic | ρ^ho(A0.1, 0.97, x = 400) < ρ^ho(A1, 0.97, x = 400) |
| D2 | Diagnostic | max over configurations and ε* of \|ε1^ho − ε*\| < 0.005 |

**Verdict:** NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 is not evaluable; SUPPORTED if C1–C4 are all confirmed; NOT SUPPORTED if C1 and C4 are both refuted; PARTIAL otherwise. A value equal to a margin is REFUTED (except S2, ≥). Differences and ratios (C1, C4, S3, S4, S5, D2) are rounded to 10 decimals like the means, and the same rounded number is compared and reported (0.82 − 0.80 counts as exactly 0.02).

**C4 margin.** "Practically the same" = |Δf_fit^ho(0.97)| < 0.02 at each scale, the same margin as C1, so multiple scattering is judged on the scale used for the material itself. In v4.0 the per-seed sd of f_fit^ho(0.97) was 0.011; at s = 0.1 (≈10× fewer conversions) the expected standard error of a 50-seed mean is about 0.005.

## Pre-freeze checks

- **G0 (closure):** PASS — 900 rows, 0 mismatches, max relative deviation 0, worker state exact.
- **Smoke test:** PASS (all seven configurations, seed 0, values not printed).
- **Logic tests:** 97 passed, 0 failed (including values just below, at and just above each affected margin).
- **Review fix before publication (disclosed):** the first draft compared unrounded differences while displaying rounded ones, and G0/G1 did not require each (seed, arm, x) exactly once or check the calibration seed per row. Both fixed; G0 and smoke rerun; first-build logs in `superseded/`. No registered seed was run in either build.

## Limits

LHCb VELO layout, not an FCC-ee detector; the RF foil is scaled too (FCC-ee has a thin beam pipe); one effective MS term scaled by √s (no Highland logarithm); f_fit and N_fit are toy proxies, not CPU time; FCC-ee plans tt̄ at a representative √s ≈ 365 GeV with a threshold scan, and the toy's photon spectrum is not changed. Nothing is calibrated to any detector.

## Reproduce

```
python run_v40b_prereg.py --closure   # G0 only (~10 min on 2 cores)
python run_v40b_prereg.py --smoke     # pass/fail only
python logic_tests_v40b.py
python analytic_expectations_v40b.py
python run_v40b_prereg.py             # registered run (after publication)
```

Requires Python 3 and NumPy, SciPy. Frozen modules in `frozen/` (endcap_sim.py, mtag_v24.py, mtag_v22.py) are MD5-verified at start-up.

## Files

`run_v40b_prereg.py`, `logic_tests_v40b.py`, `logic_tests_v40b_output.txt`, `analytic_expectations_v40b.py/.json`, `v40b_prefreeze_closure.json`, `closure_run.log`, `smoke_run.log`, `superseded/`, `generate_v40b_prereg.py`, the pre-registration PDF; unchanged and MD5-verified: `run_v40_prereg.py`, `velo_geom_v40.py`, `v40_prereg_per_seed.csv`, `analytic_expectations_v40.json`, `run_v37_prereg.py` … `run_v32_prereg.py`, `fitterm_v33.py`, `pileup_v32.py`, `v3*_prereg_per_seed.csv`, `frozen/`.

## License

Code: MIT. Text and figures: CC BY 4.0.
