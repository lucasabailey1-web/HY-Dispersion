"""Derive every value the HY dispersion page shows from the FRED and Alpha Vantage
files downloaded 2026-12-09. Arithmetic only: no smoothing, fitting or estimation.
Output: JSON files {rows, meta} holding derived values only (no raw series)."""
import csv, json, sys, datetime as dt
S, OUT = sys.argv[1], sys.argv[2]
CODE = open(__file__).read()
IDS = [('broad', 'Broad HY index', 'BAMLH0A0HYM2'), ('bb', 'BB', 'BAMLH0A1HYBB'),
       ('b', 'Single-B', 'BAMLH0A2HYB'), ('ccc', 'CCC & lower', 'BAMLH0A3HYC')]
D = lambda s: dt.date.fromisoformat(s)

def load(path, kc, vc):
    out = {}
    for r in list(csv.reader(open(path)))[1:]:
        if len(r) > vc and r[vc] not in ('', '.'):
            out[r[kc]] = float(r[vc])
    return out

F = {k: load(f'{S}/fred/{i}.csv', 0, 1) for k, _, i in IDS}
dates = sorted(set.intersection(*[set(v) for v in F.values()]))  # days all four publish
last = dates[-1]
target = D(last).replace(year=D(last).year - 1)
nearest = lambda t: min(dates, key=lambda d: (abs((D(d) - t).days), d))
prior = nearest(target)
bp = lambda a, b: round((a - b) * 100)

meta = lambda inputs: [{'label': 'derive.py', 'value': CODE, 'type': 'code', 'lang': 'python'},
                       {'label': 'Input', 'value': inputs}]
FRED_IN = f'FRED CSVs downloaded {dt.date.today().isoformat()}: ' + ', '.join(i for _, _, i in IDS)

def write(name, rows, inputs):
    json.dump({'rows': rows, 'meta': meta(inputs)}, open(f'{OUT}/{name}.json', 'w'))

# Levels, 12m changes, step vs band above, 3-year range
rows, above = [], None
for k, name, sid in IDS:
    s = {d: F[k][d] for d in dates}
    lo = min(s, key=lambda d: (s[d], d)); hi = max(s, key=lambda d: (s[d], d))
    chg = bp(s[last], s[prior])
    r = dict(key=k, name=name, series_id=sid, cur_date=last, cur=s[last], prior_date=prior, prior=s[prior],
             chg_bp=chg, pct_chg=round((s[last] / s[prior] - 1) * 100, 1),
             step_bp=None, step_from=None,
             low=s[lo], low_date=lo, high=s[hi], high_date=hi,
             from_low_bp=bp(s[last], s[lo]),
             pos_pct=round((s[last] - s[lo]) / (s[hi] - s[lo]) * 100),
             window_start=dates[0])
    if k != 'broad':
        if above is not None:
            r['step_bp'] = chg - above['chg_bp']; r['step_from'] = above['name']
        above = r
    rows.append(r)
write('hy_levels', rows, FRED_IN)
levels = {r['key']: r for r in rows}

# CCC / BB ratio, daily, unsmoothed
write('ratio', [{'date': d, 'ratio': round(F['ccc'][d] / F['bb'][d], 4)} for d in dates],
      f'FRED CSVs BAMLH0A1HYBB, BAMLH0A3HYC downloaded {dt.date.today().isoformat()}')

# Rebased to 100 on the comparison date
write('rebased', [dict(date=d, **{k: round(F[k][d] / F[k][prior] * 100, 2) for k, _, _ in IDS})
                  for d in dates if d >= prior], FRED_IN)

# Robustness: every common trading day within +/-45 calendar days of the comparison date as start
starts = [d for d in dates if abs((D(d) - D(prior)).days) <= 45]
chg = {d: {k: bp(F[k][last], F[k][d]) for k, _, _ in IDS} for d in starts}
rob = []
for k, name, _ in IDS:
    v = [chg[d][k] for d in starts]
    rob.append(dict(key=k, name=name, min_bp=min(v), max_bp=max(v)))
for key, name, a, b in (('step_bb_b', 'BB to single-B step', 'bb', 'b'), ('step_b_ccc', 'Single-B to CCC & lower step', 'b', 'ccc')):
    v = [chg[d][b] - chg[d][a] for d in starts]
    rob.append(dict(key=key, name=name, min_bp=min(v), max_bp=max(v)))
for r in rob:
    r.update(first_start=starts[0], last_start=starts[-1], n_starts=len(starts), end=last)
write('robust', rob, FRED_IN)

# Treasury context on the same two dates
ctx = []
for tenor, f in (('5-year', 'UST5Y'), ('10-year', 'UST10Y')):
    u = load(f'{S}/av/{f}.csv', 0, 1)
    ctx.append(dict(tenor=tenor, cur_date=last, cur=u[last], prior_date=prior, prior=u[prior], chg_bp=bp(u[last], u[prior])))
write('ust_ctx', ctx, 'Alpha Vantage TREASURY_YIELD daily, 5year and 10year (latest download in data/av)')

for r in rows: print({k: r[k] for k in ('name', 'cur', 'prior', 'chg_bp', 'step_bp', 'pos_pct')})
for r in rob: print(r['name'], r['min_bp'], r['max_bp'], r['first_start'], r['last_start'], r['n_starts'])
print(ctx)
