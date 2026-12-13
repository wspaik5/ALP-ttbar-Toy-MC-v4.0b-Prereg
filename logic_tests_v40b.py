#!/usr/bin/env python3
"""v4.0b logic tests: configuration, worker state, G0 comparison, gates, predictions, verdict.
No registered seed (350-449) is used; worker tests run on the probe path only."""
import os, sys, math, copy
import numpy as np
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR)
import run_v40b_prereg as R
from run_v40b_prereg import G, endcap_sim, ek

N = [0, 0]


def check(name, cond):
    N[0 if cond else 1] += 1
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


def main():
    # 1. seeds and configurations
    check('evaluation seeds 350-399', R.SEEDS == list(range(350, 400)))
    check('calibration seeds 400-449 (j = i + 50)', R.CAL_SEEDS == list(range(400, 450)))
    check('closure seeds are the v4.0 seeds 250-299', R.CLOSURE_SEEDS == list(range(250, 300)))
    check('new seeds disjoint from all earlier seeds 50-349', not (set(R.SEEDS + R.CAL_SEEDS) & set(R.EARLIER_SEEDS)))
    check('seven configurations, B1 not run', [R.cname(*c) for c in R.CONFIGS] ==
          ['A1', 'A0.5', 'A0.25', 'A0.1', 'B0.5', 'B0.25', 'B0.1'])
    check('budgets 0.98/0.97/0.965', R.EPS == (0.98, 0.97, 0.965))
    check('x grid 0..400', R.X_GRID == [0, 25, 50, 100, 200, 400])
    check('published MS term 1e-3 (f = 0.25)', R.MS0 == 2.0e-3 * math.sqrt(0.25) and endcap_sim.F_MAT == 0.25)

    # 2. geometry scaling
    for s in R.SCALES:
        g = R.geom_for(s)
        check(f'scale {s:g}: z and half-widths unchanged, X0 x s',
              all(a[0] == b[0] and a[2] == b[2] and a[1] == b[1] * s for a, b in zip(g['gen'], G.VELO_BANDS))
              and g['gen'] == g['tag'] and g['z_lo'] == 10.0 and g['z_hi'] == 180.0 and len(g['gen']) == 13)
    check('scale 1 equals the v4.0 VELO geometry', R.geom_for(1.0)['gen'] == list(G.VELO['gen']))
    check('arm A keeps the MS term', all(R.ms_for('A', s) == R.MS0 for s in R.SCALES))
    check('arm B scales the MS term by sqrt(s)', all(R.ms_for('B', s) == R.MS0 * math.sqrt(s) for s in R.SCALES))

    # 3. in-process state
    for arm, s in R.CONFIGS:
        ok = R.set_config(arm, s)
        st = G.state()
        x0 = np.array([b[1] for b in G.VELO_BANDS]) * s * 0.25
        check(f'{R.cname(arm, s)}: state exact, DISK_X0 = X0 s f, MS term',
              ok and np.array_equal(endcap_sim.DISK_X0, x0) and endcap_sim.MS_TERM == R.ms_for(arm, s)
              and st['mt_pconv_default'] == [tuple(map(float, b)) for b in R.geom_for(s)['tag']])
    check('restore() returns reference geometry and MS term', R.restore() and endcap_sim.MS_TERM == R.MS0)
    R.set_config('A', 0.1); endcap_sim.MS_TERM = R.MS0 * 0.5
    check('tampered MS term is detected', G.state() == G.expected_state(R.geom_for(0.1)) and
          not (endcap_sim.MS_TERM == R.ms_for('A', 0.1)))
    R.restore()

    # 4. tag density invariance under uniform scale
    import mtag_v24 as mt
    z = np.linspace(10, 180, 1701); sz = np.full_like(z, 1.0)
    ref = mt.p_conv(z, sz, [tuple(b) for b in G.VELO_BANDS]); m = ref > 0
    for s in R.SCALES[1:]:
        v = mt.p_conv(z, sz, R.geom_for(s)['tag'])
        check(f'p_conv invariant at scale {s:g} (max rel dev < 1e-12)', np.max(np.abs(v[m] / ref[m] - 1)) < 1e-12)

    # 5. worker processes (spawn) hold the configuration they were asked for
    if True:
        import multiprocessing as mp
        with mp.get_context('spawn').Pool(2) as p:
            probes = p.map(R._probe, list(R.CONFIGS))
        for (arm, s), pr in zip(R.CONFIGS, probes):
            check(f'spawn worker {R.cname(arm, s)}: state and MS term',
                  pr['ok'] and pr['state'] == G.expected_state(R.geom_for(s)) and pr['ms'] == R.ms_for(arm, s))
        check('start method is spawn', R.START_METHOD == 'spawn')

    # 6. G0 comparison on a synthetic copy of published rows
    ref = R.load_v40V()
    check('published v4.0 VELO reference has 50 x 3 x 6 rows', len(ref) == 900)


    def to_row(q):
        r = {}
        for k in R.V40_KEYS:
            if k in R.FLAGS:
                r[k] = q[k] == 'True'
            elif k in R.THR:
                r[k] = None if q[k] in ('', 'None') else float(q[k])
            else:
                r[k] = float(q[k])
        r['arm'] = q['arm']; r['x'] = int(q['x']); r['seed_i'] = int(q['seed_i']); r['cal_seed_j'] = int(q['cal_seed_j'])
        return r


    per = []
    for i in R.CLOSURE_SEEDS:
        rows = [to_row(ref[(i, a, x)]) for a in R.ARMS for x in R.X_GRID]
        per.append(dict(seed_i=i, cal_seed_j=i + 50, rows=rows, worker_state_ok=True, config='A1', ms_term=R.MS0))
    ok, d = R.g0_check(per)
    check('G0 passes on an exact copy', ok and d['n_mismatches'] == 0)
    p2 = copy.deepcopy(per); p2[3]['rows'][5]['ffitho_0.970'] *= 1 + 1e-8
    check('G0 fails on a 1e-8 relative change', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[3]['rows'][5]['ffitho_0.970'] *= 1 + 1e-10
    check('G0 tolerates 1e-10 relative change', R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows'][0]['t1ho_0.970'] += 1e-12
    check('G0 fails on a changed stage-1 threshold', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows'][0]['t_full'] = 99.0
    check('G0 fails on a changed full-tag threshold', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows'][0]['t1ho_in_cal_0.970'] = not p2[0]['rows'][0]['t1ho_in_cal_0.970']
    check('G0 fails on a flipped flag', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows'][0]['ul_full'] = float('nan')
    check('G0 fails on NaN', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); del p2[0]['rows'][0]['ul_full']
    check('G0 fails on a missing value', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2.pop()
    check('G0 fails on a missing seed', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows'][0] = copy.deepcopy(p2[0]['rows'][1])
    check('G0 fails when one row is dropped and another duplicated (900 rows kept)', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['rows'].pop(0); p2[0]['rows'].append(copy.deepcopy(p2[0]['rows'][0]))
    check('G0 fails on a duplicated (seed, arm, x) with the total kept at 900', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[2]['cal_seed_j'] = 999
    check('G0 fails on a wrong per-seed calibration seed', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[2]['rows'][4]['cal_seed_j'] = 999
    check('G0 fails on a wrong calibration seed in one row', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['ms_term'] = R.MS0 * 0.5
    check('G0 fails when a worker reports a different MS term', not R.g0_check(p2)[0])
    p2 = copy.deepcopy(per); p2[0]['config'] = 'B0.5'
    check('G0 fails when a worker reports another configuration', not R.g0_check(p2)[0])

    # 7. G1 counts and G2 on synthetic rows
    def syn_seed(i, cfg, nb=1000):
        rows = []
        for a in R.ARMS:
            for x in R.X_GRID:
                r = dict(arm=a, x=x, seed_i=i, cal_seed_j=i + 50, ul_full=1.0, ul_pos=1.0, scanw_dev=0.0, scanw_same_t=True, B_full=0.5, S_full=1.0)
                for j, e in enumerate(R.EPS):
                    for suf in ('', 'ho'):
                        k = ek(e)
                        ff = (800 - 100 * j) / nb
                        r[f'ffit{suf}_{k}'] = ff; r[f'n_fit{suf}_{k}'] = int(round(ff * nb))
                        r[f'ell{suf}_{k}'] = 0.005; r[f'ul2s{suf}_{k}'] = 1.003; r[f't1{suf}_{k}'] = -2.0
                        r[f't2s{suf}_{k}'] = 20.0; r[f'B2s{suf}_{k}'] = 0.5
                    r[f'eps1_{k}'] = e + 0.001; r[f'eps1ho_{k}'] = e + 0.0005; r[f't1ho_in_cal_{k}'] = True
                r['n_conv_base'] = nb; r['w_conv_base'] = nb * 0.3
                rows.append(r)
        return dict(seed_i=i, cal_seed_j=i + 50, rows=rows, n_conv_base=nb, w_conv_base=nb * 0.3,
                    worker_state_ok=True, config=R.cname(*cfg), ms_term=R.ms_for(*cfg))


    cfg = ('B', 0.25)
    ps = [syn_seed(i, cfg) for i in R.SEEDS]
    ok, d = R.g1_cfg(ps, cfg)
    check('G1 passes on consistent synthetic rows', ok)
    ps2 = copy.deepcopy(ps); ps2[0]['rows'][0]['n_fit_0.970'] += 1
    check('G1 fails on inconsistent n_fit', not R.g1_cfg(ps2, cfg)[0])
    ps2 = copy.deepcopy(ps); ps2[0]['ms_term'] = R.MS0
    check('G1 fails on wrong worker MS term', not R.g1_cfg(ps2, cfg)[0])
    ps2 = copy.deepcopy(ps); ps2[0]['n_conv_base'] = 0
    check('G1 fails on zero base conversions', not R.g1_cfg(ps2, cfg)[0])
    ps2 = copy.deepcopy(ps); ps2[0]['rows'][0]['ul2s_0.970'] = 2.0
    check('G1 fails when the UL bound is violated', not R.g1_cfg(ps2, cfg)[0])
    ps2 = copy.deepcopy(ps); ps2[0]['cal_seed_j'] = 300
    check('G1 fails on a reused calibration seed', not R.g1_cfg(ps2, cfg)[0])
    ps2 = copy.deepcopy(ps); ps2[0]['rows'].pop(0); ps2[0]['rows'].append(copy.deepcopy(ps2[0]['rows'][0]))
    check('G1 fails on a duplicated (seed, arm, x) with the total kept', not R.g1_cfg(ps2, cfg)[0])
    ps2 = copy.deepcopy(ps); ps2[0]['rows'][3]['cal_seed_j'] = 401
    check('G1 fails on a wrong calibration seed in one row', not R.g1_cfg(ps2, cfg)[0])
    res = {R.cname(*c): [syn_seed(i, c) for i in R.SEEDS] for c in R.CONFIGS}
    check('G2 passes with no ceiling hits', R.g2_check(res)[0])
    for o in res['A0.1'][:3]:
        o['rows'][0]['t2sho_0.970'] = 100.0
    check('G2 fails at 3/50 = 6% (> 5%)', not R.g2_check(res)[0])
    for o in res['A0.1'][:3]:
        o['rows'][0]['t2sho_0.970'] = 20.0
    for o in res['A0.1'][:2]:
        o['rows'][0]['t2sho_0.970'] = 100.0
    check('G2 passes at 2/50 = 4%', R.g2_check(res)[0])

    # 8. predictions and verdict on synthetic aggregates
    def agg_with(**kw):
        a = {}
        base = dict(ffitho=0.83, rhoho=1.004, B=0.68, n_fit=300.0, eps1ho=0.9703, w=600.0, rho98=1.002)
        for c in R.ALLC:
            s = float(c[1:])
            for x in R.X_GRID:
                d = {}
                for e in R.EPS:
                    d[f'ffitho_{ek(e)}'] = base['ffitho'] + kw.get('dff', {}).get(c, 0.0)
                    d[f'rhoho_{ek(e)}'] = (base['rhoho'] if e != 0.98 else base['rho98']) + kw.get('drho', {}).get(c, 0.0) \
                        + (0.008 * s if x == 400 else 0.0)
                    d[f'eps1ho_{ek(e)}'] = e + 0.0003
                    d[f'n_fitho_{ek(e)}'] = base['n_fit'] * s
                d['B_full'] = base['B'] * s
                d['w_conv_base'] = base['w'] * s * kw.get('wfac', {}).get(c, 1.0)
                a[f'cfg={c},arm=M,x={x}'] = d
        return a


    gates = dict(g0_passed=True, g1_passed=True, g2_passed=True)
    P = R.evaluate_predictions(agg_with(), True, True)
    st = {p['id']: p['status'] for p in P}
    check('all predictions confirmed on the nominal synthetic aggregate', all(v == 'CONFIRMED' for v in st.values()))
    check('verdict SUPPORTED when C1-C4 confirmed', R.overall_verdict(gates, P) == 'SUPPORTED')
    P = R.evaluate_predictions(agg_with(dff={'A0.1': 0.025, 'B0.1': 0.025}), True, True); st = {p['id']: p['status'] for p in P}
    check('C1 refuted at |delta f_fit| = 0.025', st['C1'] == 'REFUTED')
    check('verdict PARTIAL when only C1 refuted', R.overall_verdict(gates, P) == 'PARTIAL')
    P = R.evaluate_predictions(agg_with(dff={'A0.1': 0.019}), True, True)
    check('C1 confirmed at |delta f_fit| = 0.019', {p['id']: p['status'] for p in P}['C1'] == 'CONFIRMED')
    P = R.evaluate_predictions(agg_with(dff={'B0.25': -0.021}), True, True); st = {p['id']: p['status'] for p in P}
    check('C4 refuted when one B configuration differs by 0.021', st['C4'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with(dff={'A0.1': 0.03, 'B0.25': -0.03}), True, True)
    check('verdict NOT SUPPORTED when C1 and C4 refuted', R.overall_verdict(gates, P) == 'NOT SUPPORTED')
    P = R.evaluate_predictions(agg_with(drho={'B0.1': 0.007}), True, True); st = {p['id']: p['status'] for p in P}
    check('C2 refuted when one configuration has rho_ho >= 1.01', st['C2'] == 'REFUTED')
    check('S4 refuted when rho differs by 0.007', st['S4'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with(wfac={'A0.1': 1.2}), True, True)
    check('S5 refuted at yield ratio 0.12', {p['id']: p['status'] for p in P}['S5'] == 'REFUTED')
    P = R.evaluate_predictions(agg_with(dff={'A1': 0.025}), True, True)
    check('S3 refuted when A1 differs from v4.0 by 0.025', {p['id']: p['status'] for p in P}['S3'] == 'REFUTED')
    check('D1 confirmed when x=400 cost falls with s', {p['id']: p['status'] for p in
                                                       R.evaluate_predictions(agg_with(), True, True)}['D1'] == 'CONFIRMED')
    def setv(a, c, k, v, x=0):
        a[f'cfg={c},arm=M,x={x}'][k] = v
    for lab, a1, a01, exp in (('just below', 0.80, 0.8199999999, 'CONFIRMED'), ('exactly at (0.80 vs 0.82)', 0.80, 0.82, 'REFUTED'),
                              ('just above', 0.80, 0.8200000001, 'REFUTED')):
        a = agg_with(); setv(a, 'A1', 'ffitho_0.970', a1); setv(a, 'A0.1', 'ffitho_0.970', a01); setv(a, 'B0.1', 'ffitho_0.970', a01)
        st = {p['id']: p for p in R.evaluate_predictions(a, True, True)}
        check(f'C1 boundary {lab}: {exp}, displayed value equals compared value',
              st['C1']['status'] == exp and st['C1']['value'][2] == round(abs(a01 - a1), 10))
    for lab, b, exp in (('just below', 0.8199999999, 'CONFIRMED'), ('exactly at', 0.82, 'REFUTED'), ('just above', 0.8200000001, 'REFUTED')):
        a = agg_with(); setv(a, 'A0.25', 'ffitho_0.970', 0.80); setv(a, 'B0.25', 'ffitho_0.970', b)
        check(f'C4 boundary {lab}: {exp}', {p['id']: p['status'] for p in R.evaluate_predictions(a, True, True)}['C4'] == exp)
    for lab, v, exp in (('just below', 0.8293887583 + 0.0199999999, 'CONFIRMED'), ('exactly at', 0.8493887583, 'REFUTED'),
                        ('just above', 0.8493887584, 'REFUTED')):
        a = agg_with(); setv(a, 'A1', 'ffitho_0.970', v); setv(a, 'A0.1', 'ffitho_0.970', v); setv(a, 'B0.1', 'ffitho_0.970', v)
        check(f'S3 boundary {lab}: {exp}', {p['id']: p['status'] for p in R.evaluate_predictions(a, True, True)}['S3'] == exp)
    for lab, b, exp in (('just below', 1.0059999999, 'CONFIRMED'), ('exactly at (1.004 vs 1.006)', 1.006, 'REFUTED'),
                        ('just above', 1.0060000001, 'REFUTED')):
        a = agg_with(); setv(a, 'A0.5', 'rhoho_0.970', 1.004); setv(a, 'B0.5', 'rhoho_0.970', b)
        check(f'S4 boundary {lab}: {exp}', {p['id']: p['status'] for p in R.evaluate_predictions(a, True, True)}['S4'] == exp)
    for lab, w01, exp in (('just inside 0.11', 0.0329999999, 'CONFIRMED'), ('exactly 0.11 (0.033/0.3)', 0.033, 'REFUTED'),
                          ('just above 0.11', 0.0330000001, 'REFUTED'), ('exactly 0.09 (0.027/0.3)', 0.027, 'REFUTED'),
                          ('just inside 0.09', 0.0270000001, 'CONFIRMED')):
        a = agg_with(); setv(a, 'A1', 'w_conv_base', 0.3); setv(a, 'A0.1', 'w_conv_base', w01)
        check(f'S5 boundary {lab}: {exp}', {p['id']: p['status'] for p in R.evaluate_predictions(a, True, True)}['S5'] == exp)
    for lab, e1, exp in (('just below', 0.9749999999, 'CONFIRMED'), ('exactly at (0.975 vs 0.97)', 0.975, 'REFUTED'),
                         ('just above', 0.9750000001, 'REFUTED')):
        a = agg_with(); setv(a, 'B0.25', 'eps1ho_0.970', e1)
        check(f'D2 boundary {lab}: {exp}', {p['id']: p['status'] for p in R.evaluate_predictions(a, True, True)}['D2'] == exp)
    P = R.evaluate_predictions({}, False, True)
    check('predictions NOT EVALUATED when gates fail', all(p['status'] == 'NOT EVALUATED' for p in P))
    check('verdict NOT EVALUATED on G0 failure', R.overall_verdict(dict(gates, g0_passed=False), P).startswith('NOT EVALUATED'))
    P = R.evaluate_predictions(agg_with(), True, False)
    check('verdict INDETERMINATE (ceiling) on G2 failure',
          R.overall_verdict(dict(gates, g2_passed=False), P) == 'INDETERMINATE (ceiling)')

    print(f"\n{N[0]} passed, {N[1]} failed")
    sys.exit(1 if N[1] else 0)


if __name__ == '__main__':
    main()
