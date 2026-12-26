# End-to-end simulation of the chains and of two defenses

Testbed for Section 6 of the paper. Every parameter is an **assumption** (the SATERA design parameters, its clock
filter and its integrity monitor are not published); the results show what a design of this kind does, not what
SATERA does. Parameters are named constants at the top of each script.

| Script | What it does | Output |
|---|---|---|
| `sim_core.py` | Walker-Star constellation (200 satellites, 500 km, 86 deg), pseudoranges, Gauss-Newton multilateration at known altitude, chi-square residual test (P_FA 1e-3) and protection level (P_MD 1e-3) | library |
| `exp_window.py` | E1: is the analytic stealth window (`geometry/raim.py`) right? Linearity of the nonlinear solver, false-alarm and missed-detection calibration, predicted against simulated probability of an undetected breach; nominal geometry and after T2.04 keeps 4 reports | `results_window.json` |
| `exp_l1.py` | E2: the L1 side of the window. Reconstructed onboard clock filter (GNSS + PTP, innovation, consistency and drift-compliance checks); largest clock bias induced without an alarm by biasing GNSS (T1.11), PTP (T2.06) or both | `results_l1.json` |
| `exp_chain.py` | E3: attack chains over 10-min flights (clock bias, T2.04, T2.01, T3.06), with the L3 monitor, the ADS-B cross-check and the defenses D1 (protection-level alarm) and D2 (dropped-report monitor) | `results_chain.json` |
| `exp_l1_duration.py` | E2b: how the undetected clock error of the joint attack grows with the duration of the attack, 10 min to 8 h, 2000 runs per rate (alarm in at most 5 % of the runs: 17 m after 10 min, 31 m after 20 min, 60 m after 1 h, 71 m after 2 h), and how often an alarm is raised on the way to 175 m and 441 m | `results_l1_duration.json` |
| `exp_limit.py` | E6: the window, the clock route and the coordinated biases with a limit of 185.2 and 926 m in place of 350 m | `results_limit.json` |
| `exp_coordinated.py` | E5: coordinated biases on the reports of a target (T2.01) or on the whole ephemeris (T3.03, T4.02), against the residual test, D1 and the cross-check | `results_coordinated.json` |
| `exp_w5.py` | E4: assumption W5. A solver that also estimates one clock offset per satellite from all aircraft in view, against the per-aircraft solver | `results_w5.json` |

```
cd simulation && python exp_window.py && python exp_l1.py && python exp_chain.py && python exp_w5.py && python exp_l1_duration.py && python exp_coordinated.py && python exp_limit.py   # about 15 min
```
`exp_chain.py` draws 60 random flights and keeps the 17 in which at least one satellite stays in view for the whole 10 min; `trajectories: 60`
in `results_chain.json` is the number drawn, and the shares are over the 10,200 seconds of the 17 flights. `exp_coordinated.py` uses all 60 flights.

Requirements: numpy, scipy. Seeds are fixed in each script.
