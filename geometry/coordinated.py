"""Coordinated biases, altitude error and reference transmitters (assumed variant A, 10 x 20, 0 deg).

Extends raim.py, whose stealth window concerns a bias on ONE satellite. Same samples (hdop2.geom), same unknowns
(east, north, emission-time term; altitude as reported by the aircraft), same requirement (350 m) and clock bound (30 m).

 A. Every clock in view biased by up to eps_L1, with signs and sizes chosen by the adversary, residual test ignored:
    largest horizontal displacement  max_theta eps * sum_i |u_theta . K_i|.  An upper bound for every coordinated
    clock attack (upstream PTP asymmetry, T4.01), because it assumes that no L3 check fires.
 A2. The same when the emission-time term absorbs the common part: automatically included, since K * 1 = (0, 0, 1).
 B. Bias vector b = G c in the column space of G (Liu et al. 2009): zero residual, displacement e_req. The emission-time
    part of c is free, so the smallest possible bias on the most-biased satellite is half the spread of the projections;
    it is given for the easiest direction and compared with the clock bound. Two entries of b can be made zero, so the
    adversary needs all but two of the reports.
 C. Altitude error dh of the aircraft (the solver takes the altitude as known): horizontal displacement |K (dh sin el)|
    per 100 m, and the share of samples in which the residual test (sigma = 30 m) flags it.
 D. The same as A for m = 6, 4 and 3 reports left (adversarial choice over 400 random subsets).
 E. Reference transmitters at known positions: receptions needed to separate an offset of eps on one of n satellites from
    range noise sigma, comparing that satellite with the mean of the others (P_FA two-sided, P_MD; analytic, not simulated).
Run from the directory geometry/ of the repository. Output: coordinated_results.json. Seed 7.
"""
import json, numpy as np
from scipy.stats import chi2, ncx2, norm
from hdop2 import *
from hdop import *
EREQ, EPS = 350.0, 0.2998 * 100
TH = np.linspace(0, np.pi, 181); U = np.column_stack([np.cos(TH), np.sin(TH)])
rng = np.random.default_rng(7)

def Gm(E, N): return np.column_stack([-E, -N, np.ones(len(E))])
def worst(K): return (np.abs(U @ K[:2]).sum(1)).max()          # m of displacement per m of bound, all satellites
def stat(x): x = np.asarray(x); return dict(median=float(np.median(x)), p99=float(np.percentile(x, 99)), max=float(x.max()))

rows = geom(10, 20, 1, 0.0)
one, allb, zmax, zk, alt, flag, ns = [], [], [], [], [], [], []
for l, E, N in rows:
    G = Gm(E, N); K = np.linalg.pinv(G); n = len(E); ns.append(n)
    one.append(np.sqrt((K[:2] ** 2).sum(0)).max() * EPS); allb.append(worst(K) * EPS)
    # B: b = G c, c = (d cos, d sin, c0); c0 free. smallest max|b| = half the spread of the projections
    P = -(E[:, None] * U[:, 0] + N[:, None] * U[:, 1]) * EREQ    # n x directions
    P2 = np.concatenate([P, -P], 1)
    zmax.append(((P2.max(0) - P2.min(0)) / 2).min())            # easiest direction, m of bias on the worst satellite
    # C: altitude error dh: true range changes by dh * sin(el) to first order
    up = np.sqrt(np.clip(1 - E ** 2 - N ** 2, 0, None))
    dy = 100.0 * up; e = K[:2] @ dy; alt.append(np.hypot(*e))
    r = dy - G @ (K @ dy); lam = (r @ r) * 9 / 30.0 ** 2          # dh = 300 m, sigma = 30 m
    flag.append(1 - ncx2.cdf(chi2.ppf(1 - 1e-3, n - 3), n - 3, lam) if n > 3 else 0.0)
out = dict(samples=len(rows), n_median=float(np.median(ns)), n_min=int(min(ns)),
           A_single_clock_m=stat(one), A_all_clocks_m=stat(allb),
           B_zero_residual_bias_needed_m=dict(min=float(np.min(zmax)), p1=float(np.percentile(zmax, 1)), median=float(np.median(zmax))),
           C_altitude_displacement_per_100m=stat(alt), C_flagged_share_dh300_sigma30=float(np.mean(flag)))
sel = rng.permutation(len(rows))[:1200]
for m in (6, 4, 3):
    w1, wa = [], []
    for i in sel:
        l, E, N = rows[i]; n = len(E)
        if n < m: continue
        b1 = ba = 0
        for _ in range(400):
            c = rng.choice(n, m, replace=False); K = np.linalg.pinv(Gm(E[c], N[c]))
            b1 = max(b1, np.sqrt((K[:2] ** 2).sum(0)).max()); ba = max(ba, worst(K))
        w1.append(b1 * EPS); wa.append(ba * EPS)
    w1, wa = np.array(w1), np.array(wa)
    out[f'D_keep{m}'] = dict(samples=len(w1), share_single_ge_req=float((w1 >= EREQ).mean()), share_all_ge_req=float((wa >= EREQ).mean()))
sig, off, nsat = 30.0, 30.0, 7
z = norm.ppf(1 - 1e-3 / 2) + norm.ppf(1 - 1e-3)
out['E_reference_transmitter'] = dict(sigma_m=sig, offset_m=off, satellites=nsat, receptions=float((z * sig / off) ** 2 * (1 + 1 / (nsat - 1))))
json.dump(out, open('coordinated_results.json', 'w'), indent=1); print(json.dumps(out, indent=1))
