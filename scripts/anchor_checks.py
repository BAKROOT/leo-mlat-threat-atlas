"""Two checks on the PA-DREAD anchors, quoted in Section 4.8 of the paper.
Usage (from the repository root):   python scripts/anchor_checks.py        Requires numpy, scipy, openpyxl.
 1. Damage lowered to 3 (flagged degradation) wherever Damage >= 4 and the first check that flags the effect is at L1 to L3.
 2. Exploitability of every T3 attack (2) scored as T2 (3)."""
import openpyxl, numpy as np
from scipy.stats import spearmanr
ws = openpyxl.load_workbook('data/catalogue/LEO_MLAT_Threat_Catalogue_v2_0.xlsx', data_only=True)['Catalogue']
rows = list(ws.iter_rows(min_row=4, values_only=True)); ix = {h: i for i, h in enumerate(rows[0]) if h}
R = [r for r in rows[1:] if r[0] and str(r[0]).startswith('T') and r[ix['D']] is not None]
col = lambda k: np.array([float(r[ix[k]]) for r in R]); ids = np.array([r[0] for r in R])
band = lambda s: np.digitize(s, [10, 15, 20])
D, E = col('D'), col('E')
for p in ('strong', 'weak'):
    S, Di = col('S ' + p), col('Di ' + p)
    for name, S2 in (('Damage 3 if flagged', S - D + np.where((D >= 4) & (Di <= 3), 3, D)), ('T3 scored as T2', S - E + np.where(E == 2, 3, E))):
        ch = band(S) != band(S2)
        print(p, '|', name, '| bands changed:', ch.sum(), 'of', len(R), ' '.join(ids[ch]), '| High or Critical: %.0f -> %.0f %%' % (100 * (band(S) >= 2).mean(), 100 * (band(S2) >= 2).mean()), '| rank correlation %.2f' % spearmanr(S, S2)[0])
