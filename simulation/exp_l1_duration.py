"""E2b. How the undetected clock error of the joint attack grows with the duration of the attack.

Same assumed clock filter and checks as exp_l1.py. Both inputs (GNSS, T1.11, and PTP, T2.06) are biased together by a ramp
that does not stop, for 10 min to 8 h. The checks bound the rate of the bias, not its size, so the 30 m of assumption W1
stand for an attack of about 20 min and are not a ceiling. RUNS runs per rate, simulated in parallel (vectorised form of
run() in exp_l1.py). Reported per duration:
  share of runs with an alarm when there is no attack (the oscillator's own drift trips the drift check in long runs);
  largest clock error that one clock can be given with an alarm in at most 5 % of the runs, and the rate that gives it
  (given only up to 2 h, because after that the filter alarms in more than 5 % of the runs without any attack);
  share of runs with an alarm when the ramp ends at 175 m (350 m of position error if EVERY clock in view is biased by it
  with the worst signs and no L3 check fires, geometry/coordinated.py; 92.6 m for a limit of 185.2 m), 195 m (the smallest bias on the most biased clock
  of a set that leaves no residual) and 441 m (350 m through ONE satellite, gain 0.79).
Output: results_l1_duration.json.
"""
import json, re, os, numpy as np

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'exp_l1.py'), encoding='utf-8').read()
exec(src[src.index('import json'):src.index('def run(')])                    # parameters of exp_l1.py
RUNS, WARM = 2000, 120
MINUTES = (10, 20, 40, 60, 120, 240, 480)
GRID = (0.002, 0.004, 0.006, 0.008, 0.01, 0.0125, 0.015, 0.0175, 0.02, 0.0225, 0.025, 0.0275, 0.03, 0.035, 0.04, 0.045, 0.05, 0.06)
TARGETS = (92.6, 175.0, 195.0, 441.0)
RATES = tuple(sorted(set(GRID) | {b / (60 * k - 150) for b in TARGETS for k in MINUTES if b / (60 * k) < 0.1}))   # 150 s: mean of the last 5 min

def ramps(rates, tend, seed=1):
    """returns first alarm time and the estimated-minus-true offset averaged over the last 300 s before each checkpoint"""
    g = np.random.default_rng(seed); R = np.asarray(rates)[:, None]; m = len(rates)
    marks = {T0 + 60 * k: k for k in MINUTES if T0 + 60 * k <= tend}
    xt = np.zeros((2, RUNS)); x = np.zeros((2, m, RUNS)); P = np.diag([100.0, 1e-4]); F = np.array([[1, 1], [0, 1.0]]); Q = np.diag([QX, QY])
    diff = np.zeros((W, RUNS)); alarm = np.full((m, RUNS), np.inf); err = np.zeros((300, m, RUNS)); out = {}
    thr_c = GATE * np.sqrt((SG ** 2 + SP ** 2) / W)
    for t in range(tend):
        xt = F @ xt + np.array([g.normal(0, np.sqrt(QX), RUNS), g.normal(0, np.sqrt(QY), RUNS)])
        a = R * max(0, t - T0); ng, np_ = g.normal(0, SG, RUNS), g.normal(0, SP, RUNS)
        x = np.array([x[0] + x[1], x[1]]); P = F @ P @ F.T + Q; bad = np.zeros((m, RUNS), bool)
        for v, s in ((ng, SG), (np_, SP)):
            z = xt[0] + v + a; S = P[0, 0] + s ** 2; nu = z - x[0]
            bad |= np.abs(nu) / np.sqrt(S) > GATE
            K = P[:, 0] / S; x = x + K[:, None, None] * nu; P = P - np.outer(K, P[0, :])
        diff[t % W] = ng - np_                                               # the joint bias cancels in the difference
        if t + 1 >= W: bad |= np.abs(diff.mean(0)) > thr_c
        bad |= np.abs(x[1]) > YMAX
        if t > WARM: alarm = np.where(bad & np.isinf(alarm), t, alarm)
        err[t % 300] = x[0] - xt[0]
        if t + 1 in marks: out[marks[t + 1]] = (np.isfinite(alarm).mean(1), err.mean(0).mean(1))
    return out

if __name__ == '__main__':
    res = ramps((0.0,) + RATES, T0 + 60 * max(MINUTES)); out = {'runs': RUNS, 'rule': 'shares of runs with an alarm of one clock filter'}
    for k in MINUTES:
        al, e = res[k]; d = {'alarm_share_without_attack': round(float(al[0]), 3)}
        ok = [(float(e[i]), RATES[i - 1]) for i in range(1, len(al)) if RATES[i - 1] in GRID and al[i] <= 0.05]
        if al[0] <= 0.05: best = max(ok); d['largest_clock_error_with_alarm_in_5_percent_m'] = round(best[0], 1); d['rate_m_per_s'] = best[1]
        for b in TARGETS:
            r = b / (60 * k - 150)
            if r in RATES: i = RATES.index(r) + 1; d['alarm_share_when_ramp_ends_at_%d_m' % b] = round(float(al[i]), 3); assert abs(e[i] - b) < 3, (k, b, e[i])
        d['by_rate'] = {'%g' % r: {'alarm_share': round(float(al[i + 1]), 3), 'induced_m': round(float(e[i + 1]), 1)} for i, r in enumerate(RATES) if r in GRID}
        out['%d min' % k] = d; print(k, 'min', {a: b for a, b in d.items() if a != 'by_rate'}, flush=True)
    json.dump(out, open('results_l1_duration.json', 'w'), indent=1)
