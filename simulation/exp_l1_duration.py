"""E2b. How the undetected clock error of the joint attack grows with the duration of the attack.

Same assumed clock filter, checks, seeds and acceptance rule as exp_l1.py (at most 1 alarm in 20 runs). Both inputs
(GNSS, T1.11, and PTP, T2.06) are biased together by a ramp that does not stop, for 10, 20, 40 and 60 min. The 31 m of
exp_l1.py is the value for 20 min and is not a ceiling: the checks bound the rate of the bias, not its size.
Output: results_l1_duration.json.
"""
import json, re, os, numpy as np

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'exp_l1.py'), encoding='utf-8').read()
exec(src[src.index('import json'):src.index('def false_alarms')])          # filter, checks and parameters of exp_l1.py

RATES = (0.01, 0.015, 0.02, 0.025, 0.03, 0.035, 0.04, 0.05, 0.06, 0.08, 0.1)
out = {}
for minutes in (10, 20, 40, 60):
    TEND = T0 + 60 * minutes
    base = [run('none', 0, 0, seed=k) for k in range(RUNS)]
    rows = {}; best = (0.0, None)
    for r in RATES:
        e = [run('joint', r, 1e9, seed=k) for k in range(RUNS)]
        alarms = sum(t is not None for t, _ in e)
        ind = [abs(x - b) for (t, x), (tb, b) in zip(e, base) if t is None and tb is None]
        rows[str(r)] = {'alarms_in_%d_runs' % RUNS: alarms, 'induced_m': round(min(ind), 1) if ind else None}
        if alarms <= RUNS // 20 and ind and min(ind) > best[0]: best = (float(min(ind)), r)
    out['%d min' % minutes] = {'false_alarms_without_attack': sum(t is not None for t, _ in base),
                               'largest_undetected_clock_error_m': round(best[0], 1), 'rate_m_per_s': best[1], 'by_rate': rows}
    print(minutes, 'min', out['%d min' % minutes], flush=True)
json.dump(out, open('results_l1_duration.json', 'w'), indent=1)
