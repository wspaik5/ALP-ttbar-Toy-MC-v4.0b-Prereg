#!/usr/bin/env python3
"""v4.0b Pre-Registration PDF generator. Reads only: the published v4.0 per-seed file
(seeds 250-299), the v4.0b analytic expectation, the VELO geometry module, the pre-freeze
closure (G0) result, the smoke log and the logic-test output. No v4.0b quantity on a
registered seed (350-449) is read; none exists at freeze."""
import os, io, json, csv, re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
import velo_geom_v40 as G

_DIR = os.path.dirname(os.path.abspath(__file__))
DOI = '10.5281/zenodo.25147235'
V40_POST = '10.5281/zenodo.25116853'
V40_PRE = '10.5281/zenodo.25037192'
V37_POST = '10.5281/zenodo.24999100'
V37_PRE = '10.5281/zenodo.24975644'
DATE = '2026-12-13'
AUTHOR = 'Won Shik Paik'

# ── inputs ──
P40 = {}
with open(os.path.join(_DIR, 'v40_prereg_per_seed.csv')) as f:
    for r in csv.DictReader(f):
        if r['geom'] == 'V':
            P40.setdefault((r['arm'], int(r['x'])), []).append(r)


def col(k, arm='M', x=0):
    return np.array([float(r[k]) for r in P40[(arm, x)]])


def rho(k, arm='M', x=0):
    return np.array([float(r[k]) / float(r['ul_full']) for r in P40[(arm, x)]])


F97 = col('ffitho_0.970'); F97_M, F97_SD = F97.mean(), F97.std(ddof=1)
E97 = col('eps1ho_0.970'); E97_M, E97_SD = E97.mean(), E97.std(ddof=1)
R97 = rho('ul2sho_0.970'); R97_M, R97_SD = R97.mean(), R97.std(ddof=1)
R98_M = rho('ul2sho_0.980').mean()
R97_400 = rho('ul2sho_0.970', x=400).mean()
BF_M = col('B_full').mean()
N_B_OVER = int((col('B_full') > 2.25).sum())
E_DEV = max(abs(col(f'eps1ho_{e}').mean() - float(e)) for e in ('0.980', '0.970', '0.965'))
AN = json.load(open(os.path.join(_DIR, 'analytic_expectations_v40b.json')))
CLO = json.load(open(os.path.join(_DIR, 'v40b_prefreeze_closure.json')))
SMOKE = open(os.path.join(_DIR, 'smoke_run.log')).read()
LT = re.search(r'(\d+) passed, (\d+) failed', open(os.path.join(_DIR, 'logic_tests_v40b_output.txt')).read())
SC = AN['scales']

# ── styles (as v4.0) ──
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
                   ('DejaVu-BoldItalic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name, path))
registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold', italic='DejaVu-Italic', boldItalic='DejaVu-BoldItalic')
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1'); LTGREEN = HexColor('#e8f5e9')
sTitle = ParagraphStyle('T', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('S', fontName=FONT, fontSize=10, leading=13, textColor=GREY, alignment=TA_CENTER, spaceAfter=6*mm)
sSubMain = ParagraphStyle('SM', parent=sSub, fontSize=11, textColor=BLUE)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE, spaceBefore=7*mm, spaceAfter=3*mm, keepWithNext=1)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE, spaceBefore=4*mm, spaceAfter=2*mm, keepWithNext=1)
sBody = ParagraphStyle('B', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bu', parent=sBody, leftIndent=6*mm, firstLineIndent=-3*mm, spaceAfter=1.5*mm)
sCap = ParagraphStyle('C', fontName=FONTI, fontSize=8, leading=10, textColor=GREY, spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFoot = ParagraphStyle('F', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY, alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Bx', parent=sBody, backColor=LTYELLOW, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sGreen = ParagraphStyle('G', parent=sBody, backColor=LTGREEN, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)
lp, ffit, epss = "λ<sub>pos</sub>", "f<sub>fit</sub>", "ε*"
ULf, UL2, ell = "UL<sub>full</sub>", "UL<sub>2s</sub>", "ℓ"
t1ho, rhoho, ffho, e1ho = "t<sub>1</sub><super>ho</super>", "ρ<super>ho</super>", "f<sub>fit</sub><super>ho</super>", "ε<sub>1</sub><super>ho</super>"
X0 = "X/X<sub>0</sub>"
nb, nf = "N<sub>conv</sub>", "N<sub>fit</sub>"


def P(t, s=sBody):
    return Paragraph(t, s)


def H(c):
    return [P(x, sTH) for x in c]


def table(h, rows, w):
    t = Table([h] + rows, colWidths=w, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return t


def pc(v, d=2):
    return f"{(v - 1) * 100:+.{d}f}%"


COLS = {'1': '#1f4e79', '0.5': '#3f7fbf', '0.25': '#7fb0dd', '0.1': '#c3dcf0'}


def fig():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), dpi=200, gridspec_kw=dict(width_ratios=[1.2, 1]))
    a = ax[0]
    for s, c in COLS.items():
        sv = float(s)
        for k, (zc, x0, hw) in enumerate(G.VELO_BANDS):
            a.bar(zc, 100 * x0 * sv, width=2 * hw + 1.6, color=c, align='center', edgecolor='white', lw=0.3,
                  label=f's = {s}' if k == 0 else None)
    a.set_xlim(0, 190); a.set_ylim(0, 1.15)
    a.set_xlabel('z (mm)', fontsize=7.5); a.set_ylabel(r'generated $X/X_0$ per band (%), before $f$', fontsize=7.5)
    a.set_title('(a) the 13 VELO bands at the four scales (overlaid)', fontsize=8, loc='left')
    a.tick_params(labelsize=6.5); a.legend(fontsize=6, frameon=False, loc='upper right', ncol=2)
    a = ax[1]
    ss = np.array([1, 0.5, 0.25, 0.1])
    n = np.array([SC[f'{s:g}']['expected_conversions_of_1p5M_photons'] for s in ss])
    a.plot(ss, n / n[0], 'o-', color='#1f4e79', ms=4, lw=1.4, label=r'conversion yield / yield(s = 1)')
    a.plot(ss, np.sqrt(ss), 's--', color='#c0504d', ms=3.5, lw=1.2, label=r'MS term, arm B ($\propto\sqrt{s}$)')
    a.plot(ss, np.ones_like(ss), ':', color='#c0504d', lw=1.0, label='MS term, arm A (unchanged)')
    for xv, lab in ((0.25, 'IDEA-like\nfirst layer'), (0.1, 'curved\nMAPS-like')):
        a.axvline(xv, color='#999999', lw=0.6, ls='-.'); a.text(xv * 1.07, 0.78, lab, fontsize=5.3, color='#666666')
    a.set_xscale('log'); a.set_xticks([0.1, 0.25, 0.5, 1]); a.set_xticklabels(['0.1', '0.25', '0.5', '1'])
    a.set_ylim(0, 1.5); a.set_xlim(0.08, 1.25)
    a.set_xlabel('material scale s', fontsize=7.5); a.set_ylabel('relative to s = 1', fontsize=7.5)
    a.set_title('(b) analytic expectation', fontsize=8, loc='left')
    a.tick_params(labelsize=6.5); a.legend(fontsize=5.6, frameon=False, loc='upper left')
    fig.tight_layout()
    bb = io.BytesIO(); fig.savefig(bb, format='png'); plt.close(fig); bb.seek(0)
    return bb


OUT = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v4.0b_Pre-Registration_FCC-ee-Motivated-Material-Budget-Scan-'
                   f'of-Two-Stage-Discriminator-in-Simplified-LHCb-VELO-Geometry_{DATE}.pdf')
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v4.0b Pre-Registration', author=AUTHOR)
S = []
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v4.0b — Pre-Registration", sTitle))
S.append(P("FCC-ee-Motivated Material-Budget Scan (X/X<sub>0</sub> × 1, 0.5, 0.25, 0.1) of the Two-Stage Discriminator "
           "in the Simplified LHCb VELO Geometry", sSubMain))
S.append(P(f"{AUTHOR} (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;DOI: {DOI}"
           f"&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>Predecessor: v4.0 post-registration, DOI {V40_POST}", sSub))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY)); S.append(Spacer(1, 4*mm))

# 1
S.append(P("1. Abstract", sH1))
S.append(P(
    f"v4.0 (post-registration DOI {V40_POST}, verdict SUPPORTED) ran the two-stage scheme — a position-based "
    f"pre-selection {lp} ≥ t<sub>1</sub> keeping a fraction {epss} of the signal, then the full material tag on the "
    f"survivors — in a simplified Run 3 LHCb VELO geometry. With a held-out threshold at {epss} = 0.97 the cost was "
    f"{pc(R97_M, 2)} and the retention {E97_M * 100:.2f}%, but {ffit} = {F97_M:.3f}: 83% of the conversion candidates "
    f"still went to the full fit (arm M, x = 0). v4.0b is a short detour that keeps the 17 MeV ALP, the VELO layout and "
    f"every response rule, and multiplies the material of all 13 bands by s ∈ {{1, 0.5, 0.25, 0.1}}, motivated by the "
    f"much thinner vertex detectors proposed for FCC-ee. Arm A changes only the conversion probability; arm B also "
    f"scales the multiple-scattering term of the resolution model by √s."))
S.append(P(
    f"Per seed, three quantities are reported separately: the number of base conversion candidates {nb}, the number "
    f"sent to the full fit {nf} = {ffit}·{nb}, and {ffit} itself. Lighter material lowers {nb}; whether the pre-selection "
    f"also filters better shows up only in {ffit}. In arm A the tag's conversion density is normalised over the bands, so "
    f"a uniform scale leaves {lp} and the full tag unchanged and {ffit} is expected not to move. Four Core predictions "
    f"test this, the 1% cost bound in every configuration, a lower full-tag background, and the equivalence of arms A "
    f"and B within a pre-set margin of 0.02 in {ffit}. G0 reproduces the published v4.0 rows on the original seeds "
    f"250–299; the evaluation uses new seeds 350–399 (calibration 400–449)."))
S.append(P(
    f"<b>No pilot.</b> Seeds 350–449 have not been run, and no scaled configuration has been run on any seed except in "
    f"a smoke test on the unregistered seeds 0 and 1, which printed PASS/FAIL only. The predictions rest on the "
    f"published v4.0 results and on an analytic calculation. Before freezing, gate G0 ran configuration A1 through the "
    f"v4.0b code path and reproduced the {CLO['g0']['n_rows']} published v4.0 VELO rows exactly.", sBox))

# 2
S.append(P("2. Motivation", sH1))
S.append(P(
    f"In the toy VELO a module band is {G.MODULE_BAND_X0 * 100:.2f}% {X0} (a full module, {G.MODULE_X0 * 100:.2f}%, "
    f"halved because the toy averages over azimuth) and the RF-foil band {G.FOIL_BAND_X0 * 100:.2f}%. Vertex detectors "
    f"studied for FCC-ee aim at roughly 0.25% {X0} per layer for a conventional MAPS layer (IDEA vertex detector) and "
    f"below 0.1% for wafer-scale bent sensors [F3, F4, F7]. Against a {G.MODULE_X0 * 100:.2f}% module these correspond "
    f"to s ≈ 0.25 and s ≈ 0.1; s = 0.5 is an intermediate point. The scan asks a narrow question: in this toy, does "
    f"less material make the two-stage scheme cheaper per candidate, or only reduce the number of candidates?"))
S.append(P(
    f"<b>Status of this study.</b> v4.0b is a detour, not a step of the v4.x plan; the next VELO study (v4.1) follows "
    f"separately. The geometry stays the LHCb VELO layout with 12.5 mm module spacing and an RF foil; it is not an "
    f"FCC-ee detector, whose vertex layers sit at radii of order 1–3 cm around a thin beam pipe, in a 2 T field, and "
    f"whose tt̄ programme is planned at a representative operating point √s ≈ 365 GeV together with a scan of the "
    f"tt̄ threshold [F1]. Only the material budget is borrowed from FCC-ee.", sBox))
S.append(P("2.1 What the Scale Changes", sH2))
S.append(P(
    f"<b>Arm A (conversion probability only).</b> The generator converts a photon in band k with probability "
    f"1 − exp(−7/9 · X<sub>k</sub> · f / tanh η); with s all X<sub>k</sub> scale together. The tag's conversion density "
    f"p<sub>conv</sub> divides each X<sub>k</sub> by their sum, so it is unchanged (verified to machine precision, §5.1); "
    f"so are {lp}, the full-tag formula, the pixel-quality rule (within 50 mm of a band), Δχ²<sub>L</sub> and the "
    f"fiducial range. The signal sample does not depend on the material, so in arm A it is identical at every s, and "
    f"so are t<sub>1</sub> and {t1ho}. What changes is the conversion sample: about s times as many conversions, with "
    f"almost the same distribution over bands. {ffit} can then differ only through sampling; the full-tag optimum can "
    f"move because B is smaller."))
S.append(P(
    f"<b>Arm B (conversion probability and multiple scattering).</b> The resolution model has one multiple-scattering "
    f"term, MS = {AN['ms_term_published'] * 1e3:.1f} × 10<super>−3</super> rad·GeV (= 2 × 10<super>−3</super> · √f), "
    f"which enters the track-direction resolution √(σ<sub>pix</sub><super>2</super> + (MS/p)<super>2</super>) with "
    f"σ<sub>pix</sub> = {AN['pixel_angular_resolution_rad'] * 1e3:.1f} mrad: the vertex z resolution (free vertex and "
    f"tangent point), the pair mass and the opening-angle term Δχ²<sub>T</sub>. Arm B multiplies MS by √s, the scaling "
    f"of the Highland angle without its logarithm. This changes both the signal and the conversion samples (same "
    f"random draws, different smearing widths), so t<sub>1</sub> can move. At the lowest track momentum of the base "
    f"selection, p ≈ 3.8 GeV (p<sub>T</sub> &gt; 1 GeV at η = 2), "
    f"MS/p is {AN['scales']['1']['ms_angular_term_armA_rad']['3.8GeV'] * 1e3:.2f} mrad against 0.30 mrad; at 50 GeV "
    f"it is {AN['scales']['1']['ms_angular_term_armA_rad']['50GeV'] * 1e3:.3f} mrad. Most toy tracks have tens to "
    f"hundreds of GeV, so arm B is expected to differ little from arm A; the study tests this with a pre-set "
    f"equivalence margin (C4). The scale is applied to the whole material, including the RF foil, which an FCC-ee "
    f"detector does not have."))

# 3
S.append(P("3. Configurations and Geometry", sH1))
rows = []
for s in ('1', '0.5', '0.25', '0.1'):
    d = SC[s]
    rows.append([P(f"A{s}" + (" = B1" if s == '1' else f", B{s}"), sTDB), P(s, sTD),
                 P(f"{d['band_x0_pct_module']:.3f}%", sTD), P(f"{d['band_x0_pct_entry_foil']:.3f}%", sTD),
                 P(f"{d['conversion_probability_per_photon'] * 100:.3f}%", sTD),
                 P(f"~{d['expected_conversions_of_1p5M_photons']:,.0f}", sTD), P(f"{d['ratio_to_s1']:.4f}", sTD),
                 P(f"{d['ms_term_armB'] * 1e3:.3f}", sTD)])
S.append(table(H(["Config.", "s", "module band", "foil band (entry)", "P<sub>conv</sub> per photon", "conversions of 1.5 M",
                  "ratio to s = 1", "MS, arm B (10<super>−3</super>)"]), rows,
               [22*mm, 12*mm, 20*mm, 22*mm, 22*mm, 26*mm, 20*mm, 26*mm]))
S.append(P(f"Table 1. The seven configurations (A1 equals B1 and is run once). Band {X0} as generated before the material "
           f"scale f = 0.25 and the oblique factor; P<sub>conv</sub> after both (analytic_expectations_v40b.json). Arm A keeps "
           f"MS = 1.000 × 10<super>−3</super> rad·GeV at every s.", sCap))
S.append(RLImage(fig(), width=170*mm, height=170*mm * 2.9 / 7.2))
S.append(P("Figure 1. (a) Generated X/X<sub>0</sub> of the 13 VELO bands (RF foil at z ≈ 15 mm, twelve modules from 25 "
           "to 162.5 mm) at the four scales, overlaid. (b) Analytic expectation: the conversion yield falls almost "
           "linearly with s; the multiple-scattering term falls as √s in arm B and is unchanged in arm A. The "
           "dash-dotted lines mark the FCC-ee-motivated points.", sCap))

# 4
S.append(P("4. Experimental Design", sH1))
S.append(P("4.1 Configuration", sH2))
cfg = [
    ["Configurations", "A1, A0.5, A0.25, A0.1 (arm A); B0.5, B0.25, B0.1 (arm B); B1 = A1 is not run twice"],
    ["Geometry", "v4.0 VELO (13 bands, z = 10–180 mm), every band X/X<sub>0</sub> × s; z positions and half-widths unchanged"],
    ["Evaluation seeds", "i = 350–399 (new); the same seeds for all seven configurations"],
    ["Calibration seeds", "j = i + 50 = 400–449 (new); used only to set the held-out stage-1 threshold"],
    ["Closure seeds (G0)", "i = 250–299, calibration 300–349: the original v4.0 seeds, used only for reproduction"],
    ["Budgets", f"{epss} ∈ {{0.98, 0.97, 0.965}}, each with the in-sample and the held-out threshold; integer rule ⌈{epss}·n⌉"],
    ["Arms, overlay", "T, M (primary), M0; x ∈ {0, 25, 50, 100, 200, 400}; v3.2 overlay unchanged"],
    ["Unchanged", "17 MeV ALP and cτ, η = 2.0, f = 0.25, B = 3.8 T, sample sizes and seed formulas, tag, scans, UL proxy"],
    ["Code path", "run_v40_prereg.py and velo_geom_v40.py imported unchanged (and through them v3.7–v3.2); new: run_v40b_prereg.py"],
    ["Worker processes", "spawn; each task sets geometry and MS term inside the worker and verifies both exactly before and after the seed"],
]
S.append(table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg], [36*mm, 134*mm]))
S.append(P("4.2 Quantities", sH2))
S.append(P(
    f"Definitions as in v3.6–v4.0. {ffit} is the fraction of base conversions with {lp} ≥ t<sub>1</sub>; the cost is "
    f"ρ({epss}) = {UL2}/{ULf}; the held-out threshold {t1ho} is set on calibration seed j = i + 50 and used unchanged on "
    f"seed i; {e1ho} is the achieved retention. New per seed: {nb}, the MC count of base conversion candidates (the "
    f"published subsample cap of 100 000 is not reached at any s), its weighted yield W<sub>conv</sub> = Σw, and "
    f"{nf} = {ffit}·{nb} for every budget and threshold mode (an integer, checked in G1); also reported per x, where the "
    f"overlay moves vertices but not the base selection. Predictions use means over seeds 350–399; ρ is a mean of "
    f"per-seed ratios."))
S.append(P(
    f"<b>Reading the three counts.</b> {nf} falls with s for two reasons: fewer candidates ({nb} ∝ ~s) and, possibly, a "
    f"smaller fraction sent on ({ffit}). Per seed {nf} = {ffit}·{nb}, so {nf}(s)/{nf}(1) = [{nb}(s)/{nb}(1)] × "
    f"[{ffit}(s)/{ffit}(1)]; for means over seeds this holds up to the small seed-to-seed covariance of {ffit} and {nb}. "
    f"The first factor is the ‘fewer candidates’ effect, the second the ‘better pre-selection’ effect. C1 and C4 test "
    f"the second; S1 and S5 the first.", sBox))
S.append(P(
    f"<b>Paired comparison.</b> All configurations use the same seed formulas and random draws. Between scales the "
    f"conversion samples differ (a uniform draw decides whether and where a photon converts); arm A and arm B at the "
    f"same s share the conversion positions exactly and differ only in smearing widths.", sBody))
S.append(P("4.3 Gates", sH2))
gates = [
    ["G0", "Reproduction", f"Configuration A1 is run through the registered v4.0b worker path on the original v4.0 seeds "
     f"250–299 (calibration 300–349). Every worker must hold the v4.0 VELO state exactly (velo_geom_v40.expected_state) "
     f"and the unchanged MS term. Every published v4.0 VELO row (geometry V: 50 seeds × 3 arms × 6 x) must be reproduced: "
     f"all values relative 1e-9; t<sub>full</sub>, t<sub>pos</sub>, t<sub>1</sub>, {t1ho}, t<sub>2s</sub> and "
     f"t<sub>2s</sub><super>ho</super> exactly; flags exactly; NaN, missing value or missing row fails. Every "
     f"(seed, arm, x) must appear exactly once (a duplicated row cannot replace a missing one), and every seed record and "
     f"every row must carry calibration seed j = i + 50. On failure "
     f"v40b_g0_failure.json is written and the run stops (exit code 2) before any seed 350–449 is run."],
    ["G1", "Structure", f"Per configuration on seeds 350–399, as v4.0 G1 (in-sample ε<sub>1</sub> ≥ {epss}; {ffit} ordered; "
     f"window scan equal to the published scan; 0 ≤ {ell} ≤ 1; {UL2} ≤ {ULf}/(1 − {ell}); {t1ho} a {lp} value of the "
     f"calibration seed; finite values; seeds disjoint from each other and from 50–349), plus: every (seed, arm, x) exactly "
     f"once and j = i + 50 in every seed record and row; the worker reports the "
     f"intended configuration and MS term exactly; {nb} &gt; 0; {nf} = {ffit}·{nb} within 1e-6."],
    ["G2", "Ceiling", f"For every configuration, arm, x, {epss} and threshold mode: at most 5% of seeds with the two-stage "
     f"optimum at λ = 100 and B &gt; 0."],
]
S.append(table(H(["ID", "Gate", "Criterion"]), [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in gates], [12*mm, 24*mm, 134*mm]))

# 5
S.append(P("5. Pre-Freeze Work (Disclosed)", sH1))
S.append(P("5.1 Analytic Expectation", sH2))
S.append(P(
    f"analytic_expectations_v40b.py uses only the band list and the generator's conversion formula. The yield ratio to "
    f"s = 1 is {SC['0.5']['ratio_to_s1']:.4f}, {SC['0.25']['ratio_to_s1']:.4f} and {SC['0.1']['ratio_to_s1']:.4f} at "
    f"s = 0.5, 0.25 and 0.1 — slightly above s, because absorption in earlier bands weakens — and the RF-foil share of "
    f"conversions moves from {SC['1']['foil_share_of_conversions'] * 100:.2f}% to "
    f"{SC['0.1']['foil_share_of_conversions'] * 100:.2f}%. The tag density at s ≠ 1 differs from s = 1 by at most "
    f"{max(SC[s]['tag_density_max_rel_change_vs_s1'] for s in SC):.1g} (relative, i.e. identical in floating point) over "
    f"the fiducial range. At s = 0.1 a "
    f"seed has about {SC['0.1']['expected_conversions_of_1p5M_photons']:,.0f} conversions before cuts, against "
    f"{SC['1']['expected_conversions_of_1p5M_photons']:,.0f} at s = 1."))
S.append(P("5.2 Other Pre-Freeze Runs", sH2))
smoke_ok = 'PASS' in SMOKE
g0 = CLO['g0']
for t in [
    f"• <b>G0 (closure mode, seeds 250–299, calibration 300–349, configuration A1 applied in every worker):</b> worker "
    f"state {'exact' if g0['worker_state_ok'] else 'NOT exact'}; {g0['n_rows']} rows, {g0['n_mismatches']} mismatches, maximum relative deviation "
    f"{g0['max_rel_deviation']:g}; every (seed, arm, x) exactly once and j = i + 50 in every record and row: "
    f"{'yes' if all(g0['row_checks'].values()) else 'NO'}; {CLO['runtime_s']:.0f} s (rerun with the corrected runner). "
    f"Only published v4.0 quantities were computed.",
    f"• <b>Smoke test (pre-freeze seed i = 0, calibration seed 1, not registered):</b> {'PASS' if smoke_ok else 'FAIL'}. "
    f"It probes the worker state of all seven configurations under spawn, then runs seed 0 in each configuration "
    f"through the registered worker path and checks the row keys, counts and finiteness; it prints PASS/FAIL only, and "
    f"no value is written, read or used.",
    f"• <b>Logic tests:</b> {LT.group(1)} passed, {LT.group(2)} failed: seeds and configurations, band scaling, arm A/B "
    f"MS terms, in-process and spawn-worker state, detection of a tampered MS term, tag-density invariance, G0 failure on "
    f"a 1e-8 change, a threshold or flag change, NaN, a missing value or seed, a duplicated row replacing a missing one, "
    f"a wrong calibration seed in a seed record or a single row, and a wrong worker configuration; G1 count, row and "
    f"state checks; the G2 5% boundary; values just below, exactly at and just above the margins of C1, C4, S3, S4, S5 "
    f"(both ends) and D2 (for example 0.80 against 0.82 for C1); every other prediction and the verdict map.",
    "• <b>Review fix before publication (disclosed).</b> An external review of the first draft found two weaknesses "
    "in the evaluation code, not in the simulation: (i) differences and ratios (C1, C4, S3, S4, S5, D2) were compared "
    "unrounded but displayed rounded, so 0.82 − 0.80 = 0.0199999… was shown as 0.02 and judged CONFIRMED although the "
    "document defines a value equal to a margin as REFUTED; (ii) G0 and G1 counted rows but did not require each "
    "(seed, arm, x) to occur exactly once, nor check the calibration seed of every row. Both were corrected (§4.3, §6.2), "
    "tests just below, at and just above every affected margin and for duplicated rows and wrong calibration seeds were "
    "added, and G0 and the smoke test were rerun with the corrected runner. The first-build logs are kept in superseded/. "
    "The first-build G0 had already reproduced all 900 rows; no registered seed was run in either build.",
    "• <b>Data at freeze:</b> seeds 350–449 have not been run; no output exists for them.",
]:
    S.append(P(t, sBullet))

# 6
S.append(P("6. Hypothesis and Predictions", sH1))
S.append(P(
    f"<b>Hypothesis.</b> In this toy, reducing the material of the VELO-like layout reduces the number of conversion "
    f"candidates roughly in proportion, but does not change the fraction the position pre-selection sends to the full "
    f"fit; the 3% operating point stays under 1% cost at every scale; and scaling multiple scattering as well "
    f"(arm B) makes no practical difference to {ffit}.", sGreen))
PR = [
    ["C1", "Core", f"|{ffho}(A0.1) − {ffho}(A1)| &lt; 0.02 at {epss} = 0.97"],
    ["C2", "Core", f"{rhoho}(0.97) &lt; 1.01 in all seven configurations"],
    ["C3", "Core", "mean B<sub>full</sub>(A0.1) &lt; mean B<sub>full</sub>(A1)"],
    ["C4", "Core", f"|{ffho}(Bs) − {ffho}(As)| &lt; 0.02 at {epss} = 0.97 for every s ∈ {{0.5, 0.25, 0.1}} (equivalence margin)"],
    ["S1", "Secondary", f"mean {nf}<super>ho</super>(A0.1) &lt; mean {nf}<super>ho</super>(A0.5) &lt; mean {nf}<super>ho</super>(A1) at 0.97"],
    ["S2", "Secondary", f"{e1ho}(0.97) ≥ 0.965 in all seven configurations"],
    ["S3", "Secondary", f"|{ffho}(A1) − 0.8294| &lt; 0.02 (A1 replicates v4.0 on new seeds)"],
    ["S4", "Secondary", f"|{rhoho}(Bs) − {rhoho}(As)| &lt; 0.002 at 0.97 for every s ∈ {{0.5, 0.25, 0.1}}"],
    ["S5", "Secondary", "0.09 &lt; mean W<sub>conv</sub>(A0.1) / mean W<sub>conv</sub>(A1) &lt; 0.11"],
    ["S6", "Secondary", f"{rhoho}(A0.1, 0.98) &lt; 1.005"],
    ["D1", "Diagnostic", f"{rhoho}(A0.1, 0.97, x = 400) &lt; {rhoho}(A1, 0.97, x = 400)"],
    ["D2", "Diagnostic", f"max over configurations and {epss} of |{e1ho} − {epss}| &lt; 0.005"],
]
S.append(table(H(["ID", "Tier", "Criterion (arm M, x = 0 unless stated; means over seeds 350–399)"]),
               [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in PR], [12*mm, 22*mm, 136*mm]))
S.append(P("Configurations are named by arm and scale (A0.1 = arm A at s = 0.1); superscript ho denotes the held-out "
           "threshold.", sCap))
S.append(P("6.1 Rationale and Margins", sH2))
sem01 = F97_SD * np.sqrt(1 / SC['0.1']['ratio_to_s1']) / np.sqrt(50)
for t in [
    f"<b>C1 (shape invariance).</b> In arm A, {lp} and t<sub>1</sub> are the same at every s (§2.1), so {ffit} is the "
    f"fraction of a smaller conversion sample drawn from almost the same distribution. Its expected change is the "
    f"shift of the RF-foil share ({SC['1']['foil_share_of_conversions'] * 100:.2f}% → "
    f"{SC['0.1']['foil_share_of_conversions'] * 100:.2f}%), far below the margin. In v4.0 (geometry V, seeds 250–299) "
    f"the per-seed spread of {ffho}(0.97) was {F97_SD:.4f}; with about 10 times fewer conversions at s = 0.1 it grows to "
    f"about {F97_SD * np.sqrt(1 / SC['0.1']['ratio_to_s1']):.3f} per seed, {sem01:.4f} for a mean over 50 seeds. The "
    f"margin 0.02 is about four of those standard errors and corresponds to 2.4% of {ffit}; a larger change would mean "
    f"that the material scale changes the pre-selection economics per candidate.",
    f"<b>C2, S2, S6, D2.</b> The cost is bounded by {UL2} ≤ {ULf}/(1 − {ell}). In v4.0 the 3% cost was "
    f"{pc(R97_M, 2)} (per-seed sd {R97_SD:.4f}) and the 2% cost {pc(R98_M, 2)}; the retention {E97_M * 100:.2f}% (sd "
    f"{E97_SD * 100:.2f} pp) and the largest deviation from a target {E_DEV:.4f}. In arm A the signal sample and the "
    f"thresholds are unchanged by s, and in arm B they change only through the smearing widths, so these margins are "
    f"carried over. The UL proxy equals 3/S on a seed when that seed's B ≤ 2.25. In v4.0 the mean full-tag background "
    f"was B<sub>full</sub> = {BF_M:.3f}, but {N_B_OVER} of 50 seeds exceeded 2.25. In this low-background regime the cost "
    f"mainly reflects the signal efficiency, so it is expected to change little with s; it is not exactly independent of s.",
    f"<b>C3.</b> The background is conversions; with about s times as many, the full-tag optimum selects less of it. "
    f"C3 asks only for the order at the extreme scales.",
    f"<b>C4 (equivalence margin).</b> Arm B changes the track-direction resolution by at most "
    f"{(1 - np.sqrt(0.3 ** 2 + (1.0 * np.sqrt(0.1) / 3.8) ** 2) / np.sqrt(0.3 ** 2 + (1.0 / 3.8) ** 2)) * 100:.0f}% at "
    f"3.8 GeV (s = 0.1) and by under 0.1% above 50 GeV. ‘Practically the same’ is fixed in advance as an absolute "
    f"difference in {ffho}(0.97) below 0.02 at each scale — the same margin as C1, so that the effect of multiple "
    f"scattering is judged on the scale used for the effect of the material itself. Arms A and B at one s share the "
    f"conversion positions, so their difference is much less noisy than the C1 difference. S4 applies a tighter "
    f"margin, 0.2 percentage points, to the cost.",
    f"<b>S1, S5.</b> The ‘fewer candidates’ effect: {nf} falls with s, and the weighted yield ratio follows the analytic "
    f"value {SC['0.1']['ratio_to_s1']:.4f} (the base cuts do not depend on the material), with margin ±0.01.",
    f"<b>S3.</b> Replication of the v4.0 value {F97_M:.4f} on new seeds with the C1 margin.",
    f"<b>D1.</b> In v4.0 the 3% cost at x = 400 was {pc(R97_400, 2)}. With less background, B falls and the UL proxy "
    f"enters the 3/S regime more often; D1 asks whether this lowers the overlay cost. Diagnostic only.",
]:
    S.append(P(t, sBody))
S.append(P("6.2 Interpretation Map and Decision Rules", sH2))
imap = [
    ["C1–C4 ✓", "SUPPORTED", "Lighter material reduces the number of candidates, not the fraction sent to the full fit; "
     "the 3% point holds at every scale, and multiple scattering does not matter in this toy."],
    ["C1 ✗ and C4 ✗", "NOT SUPPORTED", "The material scale and the multiple-scattering scale both change the fraction "
     "sent to the full fit: the economics of the pre-selection depend on the material budget per candidate."],
    ["otherwise", "PARTIAL", "For example: f<sub>fit</sub> moves with the material (C1 ✗) but not with multiple "
     "scattering, or the cost bound fails in a configuration (C2 ✗)."],
]
S.append(table(H(["Core outcome", "Verdict", "Reading"]), [[P(a, sTD), P(b, sTDB), P(c, sTDL)] for a, b, c in imap],
               [32*mm, 30*mm, 108*mm]))
for t in [
    "• <b>Order.</b> G0 on seeds 250–299 (configuration A1), then seeds 350–399 with calibration 400–449 in the order "
    "A1, A0.5, A0.25, A0.1, B0.5, B0.25, B0.1; G1 and G2 before any prediction.",
    "• <b>Gate failures.</b> G0 fails: v40b_g0_failure.json, exit code 2, no seed 350–449 run, verdict NOT EVALUATED "
    "(code failure). A worker-state mismatch at any point: v40b_state_failure.json, exit code 2. G1 fails: every "
    "prediction NOT EVALUATED. G2 fails: every prediction NOT EVALUABLE, verdict INDETERMINATE (ceiling); all values "
    "are still reported.",
    "• <b>Margins.</b> Means rounded to 10 decimals; differences and ratios derived from them (C1, C4, S3, S4, S5, D2) "
    "are rounded to 10 decimals in the same way, and that rounded number is both compared with the margin and written "
    "to the scorecard (so 0.82 − 0.80 counts as exactly 0.02); a value equal to a margin is REFUTED, except S2 (≥ 0.965). C3, S1 "
    "and D1 need strict inequality. Non-finite values give NOT EVALUABLE.",
    "• <b>Verdict.</b> NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 is not evaluable; "
    "SUPPORTED if C1–C4 are all confirmed; NOT SUPPORTED if C1 and C4 are both refuted; PARTIAL otherwise.",
    f"• <b>Reporting.</b> Every configuration, budget, threshold mode, arm and x is reported, with {nb}, W<sub>conv</sub>, "
    f"{nf} and {ffit} side by side, including values no prediction uses.",
]:
    S.append(P(t, sBullet))

# 7
S.append(P("7. Interpretive Limits", sH1))
for t in [
    "• The layout is the simplified LHCb VELO of v4.0 (one line of flight at η = 2, azimuth averaged), not an FCC-ee "
    "vertex detector; only the material budget is scaled towards FCC-ee values. Radii, spacing, field, beam pipe and "
    "the e<super>+</super>e<super>−</super> event environment are not modelled.",
    "• The RF foil is scaled together with the modules; an FCC-ee detector has a thin beam pipe instead.",
    "• Arm B scales one effective multiple-scattering term by √s; the logarithmic term of the Highland formula, "
    "material between layers and per-layer scattering are not modelled.",
    f"• {ffit} and {nf} are toy proxies for the number of full fits, not CPU time; the UL proxy is not an analysis "
    f"sensitivity. Whether two stages save computation depends on the stage-1 cost per candidate (v4.0 post-registration).",
    "• At FCC-ee tt̄ production is planned at a representative √s ≈ 365 GeV, with a tt̄ threshold scan [F1]; the toy's "
    "tt̄ photon spectrum is that of the earlier hadron-collider "
    "toy and is not changed.",
    "• Nothing here is calibrated to LHCb, FCC-ee or any other detector.",
]:
    S.append(P(t, sBullet))

# 8
S.append(P("8. Archived Code and Outputs", sH1))
S.append(P(
    "run_v40b_prereg.py (registered runner: --closure, --smoke, full run), logic_tests_v40b.py and its output, "
    "analytic_expectations_v40b.py with its JSON, v40b_prefreeze_closure.json, closure_run.log, smoke_run.log, "
    "superseded/ (first-build closure and smoke logs), "
    "generate_v40b_prereg.py; unchanged and MD5-verified: run_v40_prereg.py, velo_geom_v40.py, v40_prereg_per_seed.csv, "
    "run_v37_prereg.py, v37_prereg_per_seed.csv, run_v36_prereg.py, v36_prereg_per_seed.csv, run_v35_prereg.py, "
    "v35_prereg_per_seed.csv, run_v34_prereg.py, v34_prereg_per_seed.csv, run_v33_prereg.py, fitterm_v33.py, "
    "run_v32_prereg.py, pileup_v32.py, v32_prereg_per_seed.csv, and frozen/ (endcap_sim.py, mtag_v24.py, mtag_v22.py). "
    "The registered run writes v40b_prereg_results.json, v40b_prereg_per_seed.csv and "
    "v40b_prereg_prediction_scorecard.csv."))

# 9
S.append(P("9. After This Detour", sH1))
S.append(P("Plan only: criteria, margins and validation of later studies are fixed in their own pre-registrations.", sBox))
for t in [
    "• <b>v4.1 — back to the VELO (plan of the v4.0 post-registration, unchanged).</b> With the v4.0 VELO layout fixed, "
    "compare the position-only tag, the full tag and the two-stage method (held-out threshold at ε* = 0.98 and 0.97) "
    "across the overlay settings, with the longitudinal fit term in three variants (as in v4.0, removed, and with the "
    "band distance capped at half the module spacing).",
    "• <b>v4.2 — VELO-like response.</b> Vertex resolution and the nearly field-free VELO region, one change at a time; "
    "then an η scan. v4.0b does not change this order; it is inserted before v4.1 as a detour.",
    "• <b>A stage-1 score that uses the material less bluntly.</b> If C1 holds, the full-fit fraction is a property of "
    "the score, not of the material budget; a score with a kinematic term is the lever for the economics, not thinner "
    "detectors.",
    "• <b>An FCC-ee-like geometry.</b> Barrel layers at FCC-ee radii around a beam pipe, a 2 T field and an "
    "e<super>+</super>e<super>−</super> → tt̄ sample at the representative 365 GeV operating point would be a separate study with its own pre-registration.",
]:
    S.append(P(t, sBullet))

# 10
S.append(P("10. DOI Chain", sH1))
chain = [("<b>v4.0b prereg</b>", DOI, "FCC-ee-motivated material-budget scan in the simplified LHCb VELO geometry (this document)"),
         ("v4.0 post-reg", V40_POST, "Two-stage discriminator in a simplified Run 3 LHCb VELO geometry — results (SUPPORTED)"),
         ("v4.0 prereg", V40_PRE, "Two-stage discriminator at a 3% loss budget in a simplified Run 3 LHCb VELO geometry"),
         ("v3.7 post-reg", V37_POST, "Fine loss-budget scan and held-out threshold calibration — results (SUPPORTED)"),
         ("v3.7 prereg", V37_PRE, "Fine loss-budget scan between 3% and 5% and held-out threshold calibration")]
S.append(table(H(["Version", "DOI", "Description"]), [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                                                       for a, b, c in chain], [28*mm, 50*mm, 92*mm]))
S.append(P("Earlier versions are listed in the DOI chains of the v3.1, v3.4, v3.7 and v4.0 records.", sCap))

# 11
REFS = ["[F1] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 1, arXiv:2505.00272 (2025).",
        "[F3] A. Ilg, F. Palla, Design, performance and future prospects of vertex detectors at the FCC-ee, arXiv:2506.02675 (2025).",
        "[F4] A. Ilg, A. Macchiolo, F. Palla, The vertexing challenge at FCC-ee, arXiv:2502.04071 (2025).",
        "[F7] The IDEA detector concept for FCC-ee, arXiv:2502.21223 (2025).",
        "[V1] LHCb Collaboration, The LHCb Upgrade I, JINST 19 (2024) P05065, arXiv:2305.10515.",
        "[V4] LHCb Collaboration, VELO Upgrade Module Nomenclature, LHCb-PUB-2019-008.",
        "[V5] LHCb VELO Upgrade group, The LHCb VELO Upgrade Module Construction, LHCb-DP-2024-001, arXiv:2404.13615.",
        "[P1] Particle Data Group, Review of Particle Physics: Passage of particles through matter (multiple scattering, "
        "Highland formula) and Atomic and Nuclear Properties of Materials, pdg.lbl.gov.",
        "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, LHCB-TDR-026 (2025).",
        f"[I1] {AUTHOR}, v4.0 post-registration, DOI: {V40_POST}. [I2] {AUTHOR}, v4.0 pre-registration, DOI: {V40_PRE}."]
S.append(KeepTogether([P("11. References", sH1), P(REFS[0])]))
for r in REFS[1:]:
    S.append(P(r))
S.append(Spacer(1, 5*mm)); S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Pre-registration DOI {DOI}.", sFoot))
doc.build(S)
print(OUT)
