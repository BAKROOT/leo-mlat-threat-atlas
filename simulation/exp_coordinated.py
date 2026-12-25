"""E5. Coordinated biases that mimic a consistent position (assumed model of sim_core.py, variant A, sigma = 30 m).

exp_chain.py biases one satellite. Here several inputs are biased together so that they agree on a position displaced by
DISP metres; the bound of geometry/coordinated.py says that no residual test can see such a set. Cases:
  observables, all       T2.01 on every report of the target;
  observables, all but 2 T2.01 on all but two reports (the displacement then lies along the one direction that the two
                         honest reports leave free);
  ephemeris              T3.03 or T4.02: the stored orbits of all satellites are rotated together about the Earth's centre;
  single satellite       T2.01 or T3.03 on one satellite with the bias that would give the same displacement, for comparison.
Layers: L3 residual test (P_FA 1e-3), D1 (protection level above 350 m), cross-check |MLAT - ADS-B| at 500 m and 1852 m.
Shares are over epochs, one every 5 s of 10-min flights. The standard error is taken over flights.
Output: results_coordinated.json.
"""
import json, numpy as np
from sim_core import *

EREQ, SIG, CLK, NTRAJ, DUR, STEP = 350.0, 30.0, 2.0, 60, 600, 5
c = constellation(10, 20, 1)

def shifted(p, disp, az):
    lat = np.arcsin(p[2] / np.linalg.norm(p)); lon = np.arctan2(p[1], p[0]); e, n, _ = enu_basis(lat, lon)
    q = p + disp * (np.cos(az) * n + np.sin(az) * e)
    return q / np.linalg.norm(q) * np.linalg.norm(p)

def rot(axis, ang):
    a = axis / np.linalg.norm(axis); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K

CASES = ('no attack', 'observables, all', 'observables, all but 2', 'ephemeris', 'single satellite')
res_out = {'assumptions': {'variant': '10x20, 0 deg', 'sigma_m': SIG, 'flights': NTRAJ, 'epoch_step_s': STEP}}
for DISP in (400.0, 1000.0):
    rng = np.random.default_rng(31); acc = {k: [] for k in CASES}
    for tr in range(NTRAJ):
        lat = np.radians(rng.uniform(-60, 60)); lon = rng.uniform(-np.pi, np.pi); hd = rng.uniform(0, 2 * np.pi)
        az = rng.uniform(0, 2 * np.pi); clk = rng.normal(0, CLK, len(c)); cnt = {k: np.zeros(7) for k in CASES}
        for t in range(DUR):
            p = llh_to_xyz(lat, lon); d = 250.0 / (RE + ALT_AC)
            lat += d * np.cos(hd); lon += d * np.sin(hd) / max(np.cos(lat), 1e-3)
            if t % STEP: continue
            sp = sat_pos(c, t); v = visible(sp, p); n = len(v)
            if n < 4: continue
            S = sp[v]; r0 = np.linalg.norm(S - p, axis=1); noise = clk[v] + rng.normal(0, SIG, n); q = shifted(p, DISP, az)
            _, _, _, G = solve(S, r0, p); g, hii = gains(G)
            for k in CASES:
                Suse, rho = S, r0 + noise
                if k == 'observables, all': rho = np.linalg.norm(S - q, axis=1) + noise
                elif k == 'observables, all but 2':
                    _, _, Vt = np.linalg.svd(G[:2]); w = Vt[-1]; w = w * DISP / np.hypot(w[0], w[1])
                    la = np.arcsin(p[2] / np.linalg.norm(p)); lo = np.arctan2(p[1], p[0]); e, nn, _ = enu_basis(la, lo)
                    q2 = p + w[0] * e + w[1] * nn; q2 = q2 / np.linalg.norm(q2) * np.linalg.norm(p)
                    b = np.linalg.norm(S - q2, axis=1) + w[2] - r0; b[:2] = 0; rho = r0 + b + noise
                elif k == 'ephemeris':
                    Suse = S @ rot(np.cross(p, q), DISP / np.linalg.norm(p)).T
                elif k == 'single satellite':
                    i = int(np.argmax(g)); b = np.zeros(n); b[i] = DISP / g[i]; rho = r0 + b + noise
                ph, ct, rs, G1 = solve(Suse, rho, p); alarm, hpl = monitor(rs, G1, SIG)
                err = horiz_dist(ph, p); u = err > EREQ and not alarm
                cnt[k] += [1, err > EREQ, alarm, u, u and hpl <= EREQ, u and err <= 500, u and err <= 1852]
        for k in CASES:
            if cnt[k][0]: acc[k].append(cnt[k][1:] / cnt[k][0])
    for k in CASES:
        A = np.array(acc[k]); m, s = A.mean(0), A.std(0, ddof=1) / np.sqrt(len(A))
        names = ('error_gt_350', 'L3_alarm', 'undetected_L3', 'undetected_L3_and_D1', 'undetected_L3_and_xcheck_500', 'undetected_L3_and_xcheck_1852')
        res_out['%s, %d m' % (k, DISP)] = {nm: [round(float(a), 4), round(float(b), 4)] for nm, a, b in zip(names, m, s)}
        print(DISP, k, res_out['%s, %d m' % (k, DISP)], flush=True)
json.dump(res_out, open('results_coordinated.json', 'w'), indent=1)
