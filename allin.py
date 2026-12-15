"""All-in yield approximation per band: 5-year Treasury yield + band OAS, same date. Context only."""
import json, sys
D = sys.argv[1]; CODE = open(__file__).read()
lv = json.load(open(f'{D}/hy_levels.json'))['rows']; u = json.load(open(f'{D}/ust_ctx.json'))['rows']
u5 = next(r for r in u if r['tenor'] == '5-year')
assert u5['cur_date'] == lv[0]['cur_date']
rows = []
for r in lv:
    tot = round(u5['cur'] + r['cur'], 2)
    rows.append(dict(key=r['key'], name=r['name'], date=r['cur_date'], ust5=u5['cur'], oas=r['cur'], all_in=tot,
                     rate_share_pct=round(u5['cur'] / tot * 100), credit_share_pct=round(r['cur'] / tot * 100)))
json.dump({'rows': rows, 'meta': [{'label': 'allin.py', 'value': CODE, 'type': 'code', 'lang': 'python'},
          {'label': 'Input', 'value': 'hy_levels.json (FRED-derived) and ust_ctx.json (Alpha Vantage 5-year)'}]}, open(f'{D}/all_in.json', 'w'))
for r in rows: print(r)
