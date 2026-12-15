"""Derive HYG holdings aggregates for the dashboard from an iShares holdings CSV.
Market-value weighted over fixed-income rows with a price; cash/equity/money-market rows reported, not bucketed.
Writes derived values only (no holdings rows): hyg_dist.json, hyg_sectors.json, hyg_summary.json."""
import csv, io, sys, json, collections, datetime
TODAY = datetime.date.today().isoformat()
SRC, OUT = sys.argv[1], sys.argv[2]
CODE = open(__file__).read()
L = open(SRC, encoding='utf-8-sig').read().splitlines()
asof = next(l.split(',', 1)[1].strip('"') for l in L if l.startswith('Fund Holdings as of'))
h = next(i for i, l in enumerate(L) if l.startswith('Name,Sector'))
num = lambda s: float(s.replace(',', '')) if s not in ('', '-', None) else None
fi, other = [], []
for r in csv.DictReader(io.StringIO('\n'.join(L[h:]))):
    if not r.get('Name') or num(r.get('Market Value')) is None: continue
    rec = dict(sector=r['Sector'], mv=num(r['Market Value']), px=num(r['Price']), cpn=num(r['Coupon (%)']), ytw=num(r['Yield to Worst (%)']))
    (fi if r['Asset Class'] == 'Fixed Income' and rec['px'] is not None else other).append(rec)
tot = sum(x['mv'] for x in fi)
def wavg(sel, k):
    s = [x for x in sel if x[k] is not None]; t = sum(x['mv'] for x in s)
    return round(sum(x['mv'] * x[k] for x in s) / t, 2)
B = [('below80', 'Below 80', lambda p: p < 80), ('80to90', '80 to under 90', lambda p: 80 <= p < 90),
     ('90to100', '90 to under 100', lambda p: 90 <= p < 100), ('100plus', '100 and above', lambda p: p >= 100)]
dist = []
for key, name, f in B:
    s = [x for x in fi if f(x['px'])]
    dist.append(dict(key=key, bucket=name, n=len(s), mv_bn=round(sum(x['mv'] for x in s) / 1e9, 3),
                     share_pct=round(sum(x['mv'] for x in s) / tot * 100, 2)))
sub = [x for x in fi if x['px'] < 80]; sub_tot = sum(x['mv'] for x in sub)
fs, ss, sn = collections.Counter(), collections.Counter(), collections.Counter()
for x in fi: fs[x['sector']] += x['mv']
for x in sub: ss[x['sector']] += x['mv']; sn[x['sector']] += 1
sectors = [dict(sector=s, n_sub80=sn[s], sub80_share_pct=round(v / sub_tot * 100, 1), fund_share_pct=round(fs[s] / tot * 100, 1),
                concentration_x=round((v / sub_tot) / (fs[s] / tot), 2)) for s, v in ss.most_common()]
summary = [dict(asof=asof, downloaded=TODAY, n_bonds=len(fi), mv_bonds_bn=round(tot / 1e9, 2), n_other=len(other),
                mv_other_mn=round(sum(x['mv'] for x in other) / 1e6, 1), n_sub80=len(sub), sub80_share_pct=dist[0]['share_pct'],
                sub80_cpn=wavg(sub, 'cpn'), fund_cpn=wavg(fi, 'cpn'), sub80_ytw=wavg(sub, 'ytw'), fund_ytw=wavg(fi, 'ytw'),
                sub80_min_ytw=min(x['ytw'] for x in sub if x['ytw'] is not None), n_sectors_sub80=len(ss), n_sectors_fund=len(fs))]
meta = [{'label': 'hyg_derive.py', 'value': CODE, 'type': 'code', 'lang': 'python'},
        {'label': 'Input', 'value': f'iShares HYG latest-holdings.csv, holdings as of {asof}, downloaded {TODAY} (not stored here)'}]
for name, rows in (('hyg_dist', dist), ('hyg_sectors', sectors), ('hyg_summary', summary)):
    json.dump({'rows': rows, 'meta': meta}, open(f'{OUT}/{name}.json', 'w'))
print(summary[0]); print(dist)
