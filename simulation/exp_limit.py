"""E6. How the main results change when the 350 m limit is replaced by a stricter or a looser one.

350 m is the horizontal RMS accuracy requirement stated for the design. It is used in the paper as the limit above which an
unflagged error counts as displacement, because no alert limit is published. Here the same analysis is repeated with 0.1 NM
(185.2 m) and 0.5 NM (926 m), about half and 2.6 times the requirement. They are round values chosen to bracket it, not
requirements taken from a document.
 A. Window (geometry/raim.py, variant A, 10x20, 0 deg): gain needed by a 30 m clock step, share of samples with an open L3 window
    for sigma = 10, 30, 100 m, and share with the clock route open, nominal and after T2.04 keeps 6, 4 or 3 reports
    (best of 400 subsets). Same samples, seed and subsets as raim.py for one limit; the limits share the subsets.
 B. Coordinated biases (exp_coordinated.py): all reports of a target shifted to a position 8/7 of the limit away (400 m for
    350 m); share of samples missed by the residual test, and by the residual test and D1 together.
Output: results_limit.json. Run time about 5 min.
"""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'geometry'))
import raim
from hdop2 import geom
from sim_core import constellation, sat_pos, llh_to_xyz, visible, solve, monitor, horiz_dist, enu_basis, RE, ALT_AC

LIMITS = (185.2, 350.0, 926.0); SIG = (10.0, 30.0, 100.0); EPS = raim.EPS_L1
out = {'assumptions': {'limits_m': LIMITS, 'eps_L1_m': EPS, 'sigma_m': SIG, 'P_FA': raim.P_FA, 'P_MD': raim.P_MD}, 'window': {}, 'coordinated': {}}

def opened(g, hii, n):
    """array limit x (L3 window open for each sigma ..., clock route open for sigma 30 m)"""
    r = np.zeros((len(LIMITS), len(SIG) + 1), bool); base = np.sqrt(raim.lam_det(n - 3) / np.clip(1 - hii, 1e-12, 1)) if n > 3 else np.full(n, np.inf)
    for a, lim in enumerate(LIMITS):
        lo = lim / np.maximum(g, 1e-12)
        for b, s in enumerate(SIG): r[a, b] = (lo < s * base).any()
        r[a, -1] = ((lo < 30.0 * base) & (lo <= EPS)).any()
    return r

rows = geom(10, 20, 1, 0.0); acc = []
for _, E, N in rows:
    if len(E) >= 3: g, hii = raim.analyze(E, N); acc.append(opened(g, hii, len(E)))
nom = np.mean(acc, 0); rng = np.random.default_rng(7); sel = rng.permutation(len(rows))[:1200]; drop = {}
for m in (6, 4, 3):
    acc = []
    for i in sel:
        _, E, N = rows[i]
        if len(E) < m: continue
        best = np.zeros((len(LIMITS), len(SIG) + 1), bool)
        for _ in range(400):
            c = rng.choice(len(E), m, replace=False); g, hii = raim.analyze(E[c], N[c]); best |= opened(g, hii, m)
        acc.append(best)
    drop[m] = np.mean(acc, 0)
for a, lim in enumerate(LIMITS):
    out['window']['%g m' % lim] = {'gain_needed_by_the_clock_step': round(lim / EPS, 2), 'clock_error_needed_all_in_view_m': round(lim / 2.0, 1),
        'L3_open_nominal': {'sigma %g m' % s: round(float(nom[a, b]), 4) for b, s in enumerate(SIG)}, 'clock_route_open_nominal': round(float(nom[a, -1]), 4),
        'clock_route_open_after_T2.04': {'%d reports' % m: round(float(drop[m][a, -1]), 4) for m in drop}}
    print(lim, out['window']['%g m' % lim], flush=True)

c = constellation(10, 20, 1)
def shifted(p, disp, az):
    e, n, _ = enu_basis(np.arcsin(p[2] / np.linalg.norm(p)), np.arctan2(p[1], p[0])); q = p + disp * (np.cos(az) * n + np.sin(az) * e)
    return q / np.linalg.norm(q) * np.linalg.norm(p)
for lim in LIMITS:
    rng = np.random.default_rng(31); disp = lim * 8 / 7; acc = []
    for _ in range(60):
        lat = np.radians(rng.uniform(-60, 60)); lon = rng.uniform(-np.pi, np.pi); hd = rng.uniform(0, 2 * np.pi)
        az = rng.uniform(0, 2 * np.pi); clk = rng.normal(0, 2.0, len(c)); cnt = np.zeros(4)
        for t in range(600):
            p = llh_to_xyz(lat, lon); d = 250.0 / (RE + ALT_AC); lat += d * np.cos(hd); lon += d * np.sin(hd) / max(np.cos(lat), 1e-3)
            if t % 5: continue
            sp = sat_pos(c, t); v = visible(sp, p); n = len(v)
            if n < 4: continue
            S = sp[v]; q = shifted(p, disp, az); rho = np.linalg.norm(S - q, axis=1) + clk[v] + rng.normal(0, 30.0, n)
            ph, _, rs, G = solve(S, rho, p); alarm, hpl = monitor(rs, G, 30.0); u = horiz_dist(ph, p) > lim and not alarm
            cnt += [1, not alarm, u, u and hpl <= lim]
        acc.append(cnt[1:] / cnt[0])
    A = np.array(acc); mean = A.mean(0); se = A.std(0, ddof=1) / np.sqrt(len(A))
    out['coordinated']['%g m' % lim] = {'shift_m': round(disp, 1), 'no_L3_alarm': round(float(mean[0]), 4), 'displaced_and_no_L3_alarm': [round(float(mean[1]), 4), round(float(se[1]), 4)],
                                        'and_no_D1_alarm': [round(float(mean[2]), 4), round(float(se[2]), 4)]}
    print(lim, out['coordinated']['%g m' % lim], flush=True)
json.dump(out, open(os.path.join(HERE, 'results_limit.json'), 'w'), indent=1)
