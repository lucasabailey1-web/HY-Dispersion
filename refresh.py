#!/usr/bin/env python3
"""Daily refresh for the HY dispersion dashboard (artifact 83RDKqBUyiDXYskiS6V13f).

1. Re-downloads the four ICE BofA OAS series from FRED and checks they look right.
2. Re-downloads HYG's holdings CSV from iShares and keeps a dated snapshot in holdings/.
3. Optionally refreshes 5y/10y Treasury yields from Alpha Vantage (needs ALPHAVANTAGE_API_KEY);
   without a key the last downloaded yields are reused and the script says so.
4. Recomputes every derived file the page reads (derived/*.json).
5. With --publish, asks Claude Code (headless `claude -p`) to upload the derived files and repoint
   the dashboard's datasets. Publishing goes through the Claude artifacts connector, which a plain
   script cannot call directly.

Stops with a non-zero exit, and publishes nothing, if any download or check fails.
No scheduling is set up here.
"""
import csv, datetime as dt, io, json, os, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
DATA, HOLD, OUT = HERE / 'data', HERE / 'holdings', HERE / 'derived'
SLUG = '39066130-10fb-4453-8540-8b521c9f5eaa'
FRED = ['BAMLH0A0HYM2', 'BAMLH0A1HYBB', 'BAMLH0A2HYB', 'BAMLH0A3HYC']
HYG_URL = 'https://www.ishares.com/us/products/239565/ishares-iboxx-high-yield-corporate-bond-etf/latest-holdings.csv'
UA_ISHARES = 'Mozilla/5.0'  # iShares refuses curl's default agent; FRED is fine with the default


def fail(msg):
    print(f'STOP: {msg}', file=sys.stderr)
    sys.exit(1)


def get(url, ua=None):
    """Download with curl (uses the system certificate store, unlike some python.org builds)."""
    r = subprocess.run(['curl', '-sS', '-L', '--fail', '--http1.1', '--retry', '3', '--retry-all-errors', '--max-time', '90', *(['-A', ua] if ua else []), url],
                       capture_output=True)
    if r.returncode != 0:
        fail(f'{url.split("apikey=")[0]}: curl exit {r.returncode}: {r.stderr.decode(errors="replace").strip()}')
    return r.stdout


def refresh_fred():
    last_dates = set()
    for sid in FRED:
        body = get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}').decode('utf-8-sig')
        rows = list(csv.reader(io.StringIO(body)))
        if not rows or rows[0] != ['observation_date', sid]:
            fail(f'{sid}: unexpected header {rows[:1]} (series renamed or wrong file?)')
        vals = [r for r in rows[1:] if len(r) > 1 and r[1] not in ('', '.')]
        if len(vals) < 500:
            fail(f'{sid}: only {len(vals)} values')
        for _, v in vals:
            float(v)  # raises if not numeric
        last_dates.add(vals[-1][0])
        (DATA / 'fred' / f'{sid}.csv').write_text(body)
        print(f'FRED {sid}: {rows[1][0]} to {vals[-1][0]}, {len(vals)} values')
    if len(last_dates) != 1:
        fail(f'FRED series end on different dates: {sorted(last_dates)}')
    return last_dates.pop()


def refresh_hyg():
    body = get(HYG_URL, UA_ISHARES).decode('utf-8-sig')
    lines = body.splitlines()
    if not lines or 'High Yield' not in lines[0]:
        fail(f'HYG file does not look like the HYG holdings CSV (first line: {lines[:1]})')
    asof_line = next((l for l in lines if l.startswith('Fund Holdings as of')), None)
    if not asof_line or not any(l.startswith('Name,Sector') for l in lines):
        fail('HYG file is missing the as-of line or the holdings header')
    asof = dt.datetime.strptime(asof_line.split(',', 1)[1].strip('"'), '%b %d, %Y').date().isoformat()
    snap = HOLD / f'HYG_holdings_asof_{asof}.csv'
    snap.write_text(body)
    print(f'HYG holdings as of {asof}: snapshot {snap.name} ({len(lines)} lines); {len(list(HOLD.glob("*.csv")))} snapshots kept')
    return snap


def refresh_treasury(latest):
    key = os.environ.get('ALPHAVANTAGE_API_KEY')
    if not key:
        print('Treasury: no ALPHAVANTAGE_API_KEY set; reusing last downloaded 5y/10y yields')
    else:
        for m, mat in (('5Y', '5year'), ('10Y', '10year')):
            body = get(f'https://www.alphavantage.co/query?function=TREASURY_YIELD&interval=daily&maturity={mat}&datatype=csv&apikey={key}').decode()
            if not body.startswith('timestamp,value'):
                fail(f'Alpha Vantage {mat}: unexpected response {body[:120]!r}')
            (DATA / 'av' / f'UST{m}.csv').write_text(body)
    for m in ('5Y', '10Y'):
        dates = {r[0] for r in csv.reader(open(DATA / 'av' / f'UST{m}.csv')) if r}
        if latest not in dates:
            fail(f'Treasury {m} has no value for the latest FRED date {latest}; set ALPHAVANTAGE_API_KEY or wait for the next update')


def run(script, *args):
    subprocess.run([sys.executable, '-I', str(HERE / script), *map(str, args)], check=True)


def publish():
    files = sorted(p.name for p in OUT.glob('*.json'))
    prompt = (
        f'Republish the HY dispersion dashboard artifact {SLUG} with refreshed data. '
        f'Upload these files from {OUT} with upload_asset: {", ".join(files)}. '
        'Then, for each dataset document that points at a file of the same name (datasets/hy_table -> hy_levels.json, '
        'datasets/ratio, rebased, robust, ust_ctx, hyg_dist, hyg_sectors, hyg_summary, all_in, refs -> external_refs.json), '
        'update source.url to the new upload and updated.at to now. Change nothing else on the page. '
        'Then delete the assets those datasets pointed at before. Report the new as-of dates.'
    )
    if not shutil.which('claude'):
        fail('`claude` CLI not found; derived files are ready in derived/ but were not published')
    subprocess.run(['claude', '-p', prompt], check=True)


def main():
    publish_flag = '--publish' in sys.argv
    for d in (DATA / 'fred', DATA / 'av', HOLD, OUT):
        d.mkdir(parents=True, exist_ok=True)
    latest = refresh_fred()
    snap = refresh_hyg()
    refresh_treasury(latest)
    run('derive.py', DATA, OUT)     # levels, ratio, rebased, robustness, Treasury context
    run('hyg_derive.py', snap, OUT)  # price distribution, sub-80 sectors, summary
    run('allin.py', OUT)             # all-in yield by band
    print(f'Derived files written to {OUT}')
    if publish_flag:
        publish()
    else:
        print('Not published (run with --publish to republish the dashboard).')


if __name__ == '__main__':
    main()
