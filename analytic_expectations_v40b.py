#!/usr/bin/env python3
"""v4.0b analytic expectations (no simulation; written before any seed 350-449 is run).

For each material scale s: per-photon conversion probability along the fixed-eta line of
flight through the 13 VELO bands (same formula as endcap_sim.endcap_conversions), the
expected number of conversions from 1.5 M photons, the ratio to s = 1, the share of the
RF-foil band, and the tag density invariance check (p_conv normalises X by its sum).
Arm B: the multiple-scattering term MS_TERM x sqrt(s) and the resulting angular
resolution at a few momenta.
"""
import json, os, sys
os.environ['V16_F'] = '0.25'          # E3 material scale, as in run_v32_prereg.py (set BEFORE import)
import numpy as np
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR); sys.path.insert(0, os.path.join(_DIR, 'frozen'))
import endcap_sim as es
import mtag_v24 as mt
import velo_geom_v40 as G

SCALES = (1.0, 0.5, 0.25, 0.1)
oblique = 1.0 / np.tanh(G.ETA_REF)
MS0 = float(es.MS_TERM)


def pconv_total(s):
    x = np.array([b[1] for b in G.VELO_BANDS]) * s * es.F_MAT * oblique
    p = 1 - np.exp(-7.0 / 9.0 * x)
    surv = np.cumprod(np.r_[1.0, 1 - p[:-1]])
    prob = surv * p
    return float(prob.sum()), (prob / prob.sum()).tolist()


out = dict(note='Analytic expectations for v4.0b; values do not depend on any random seed.',
           ms_term_published=MS0, f_mat=float(es.F_MAT), scales={})
P1 = pconv_total(1.0)[0]
zg = np.linspace(10.0, 180.0, 3401); sg = np.full_like(zg, 1.0)
ref_pc = mt.p_conv(zg, sg, [tuple(b) for b in G.VELO_BANDS])
ok = ref_pc > 1e-300
for s in SCALES:
    P, share = pconv_total(s)
    bands = [(z, x0 * s, hw) for z, x0, hw in G.VELO_BANDS]
    dev = float(np.max(np.abs(mt.p_conv(zg, sg, bands)[ok] / ref_pc[ok] - 1)))
    ms = MS0 * np.sqrt(s)
    out['scales'][f'{s:g}'] = dict(
        band_x0_pct_entry_foil=100 * G.VELO_BANDS[0][1] * s, band_x0_pct_module=100 * G.VELO_BANDS[1][1] * s,
        total_x0_pct_generated=100 * s * sum(b[1] for b in G.VELO_BANDS),
        effective_total_x0_pct_after_f_and_oblique=100 * s * es.F_MAT * oblique * sum(b[1] for b in G.VELO_BANDS),
        conversion_probability_per_photon=P, expected_conversions_of_1p5M_photons=1.5e6 * P,
        ratio_to_s1=P / P1, foil_share_of_conversions=share[0],
        tag_density_max_rel_change_vs_s1=dev,
        ms_term_armB=ms,
        ms_angular_term_armB_rad={f'{p:g}GeV': ms / p for p in (3.8, 10.0, 50.0, 200.0)},
        ms_angular_term_armA_rad={f'{p:g}GeV': MS0 / p for p in (3.8, 10.0, 50.0, 200.0)})
out['pixel_angular_resolution_rad'] = float(es.ANG_RES_PIXEL)
out['comment'] = ('p_conv divides each band X0 by the sum, so a uniform scale leaves the tag density and both '
                  'lambda and lambda_pos unchanged up to rounding; arm A changes only how many conversions are '
                  'generated, so f_fit is expected to be unchanged in expectation. The ratio of conversion yields '
                  'is slightly above s because absorption in earlier bands is weaker for thinner material.')
with open(os.path.join(_DIR, 'analytic_expectations_v40b.json'), 'w') as f:
    json.dump(out, f, indent=1)
for s, d in out['scales'].items():
    print(f"s={s:>5}: P_conv={d['conversion_probability_per_photon']:.5f}  N(1.5M)={d['expected_conversions_of_1p5M_photons']:8.0f}"
          f"  ratio={d['ratio_to_s1']:.4f}  foil share={d['foil_share_of_conversions']:.4f}"
          f"  tag-density change={d['tag_density_max_rel_change_vs_s1']:.1e}  MS_B={d['ms_term_armB']:.2e}")
print('pixel angular resolution', out['pixel_angular_resolution_rad'])
