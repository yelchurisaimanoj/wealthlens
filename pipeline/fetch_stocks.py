#!/usr/bin/env python3
"""Fetch NSE stock price history (3y daily) + fundamentals from Yahoo Finance,
plus index histories for benchmarks and sectors. Saves raw JSON per symbol."""
import json, os, subprocess, sys, time

import os as _os
OUT = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'stocks_raw')
os.makedirs(OUT, exist_ok=True)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36'

STOCKS = """RELIANCE TCS HDFCBANK ICICIBANK INFY HINDUNILVR ITC SBIN BHARTIARTL KOTAKBANK
LT AXISBANK ASIANPAINT MARUTI SUNPHARMA TITAN ULTRACEMCO BAJFINANCE NESTLEIND WIPRO
ONGC TMPV TATASTEEL NTPC POWERGRID M&M HCLTECH ADANIENT ADANIPORTS COALINDIA
HDFCLIFE SBILIFE BAJAJ-AUTO HINDZINC JSWSTEEL INDUSINDBK GRASIM CIPLA DRREDDY EICHERMOT
BRITANNIA APOLLOHOSP TATACONSUM DIVISLAB UPL TECHM BAJAJFINSV BPCL HEROMOTOCO LTM
TRENT VEDL SHRIRAMFIN CHOLAFIN IOC GAIL HINDPETRO PFC RECLTD SBICARD
ICICIPRULI ICICIGI HDFCAMC NAUKRI ETERNAL DMART PIDILITIND SIEMENS ABB BOSCHLTD
DLF GODREJCP MARICO DABUR COLPAL BERGEPAINT HAVELLS VOLTAS CUMMINSIND POLYCAB
AMBUJACEM ACC SHREECEM PIDILITIND MUTHOOTFIN BANDHANBNK FEDERALBNK IDFCFIRSTB AUBANK
INDIGO IRCTC CONCOR ZYDUSLIFE LUPIN AUROPHARMA ALKEM TORNTPOWER TATAPOWER ADANIGREEN""".split()

INDICES = {'^NSEI': 'Nifty 50', '^BSESN': 'Sensex', '^CNXIT': 'Nifty IT',
  '^CNXBANK': 'Nifty Bank', '^CNXAUTO': 'Nifty Auto', '^CNXPHARMA': 'Nifty Pharma',
  '^CNXFMCG': 'Nifty FMCG', '^CNXMETAL': 'Nifty Metal', '^CNXENERGY': 'Nifty Energy',
  '^CNXREALTY': 'Nifty Realty', '^CNXMEDIA': 'Nifty Media', '^CNXPSUBANK': 'Nifty PSU Bank',
  '^CNXINFRA': 'Nifty Infra', '^CNXFIN': 'Nifty Financial Services', '^NSEMDCP50': 'Nifty Midcap 50'}

def curl(url, cookie=None, timeout=25):
    cmd = ['curl', '-sS', '--max-time', str(timeout), '-A', UA]
    if cookie: cmd += ['-b', cookie]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout

def main():
    jar = os.path.join(OUT,'yck.txt')
    if not os.path.exists(jar):
        subprocess.run(['curl', '-sS', '--max-time', '15', '-c', jar, '-A', UA,
                        'https://fc.yahoo.com', '-o', '/dev/null'])
    crumb = curl('https://query2.finance.yahoo.com/v1/test/getcrumb', cookie=jar).strip()
    print('crumb ok' if crumb and '{' not in crumb else 'CRUMB FAIL', repr(crumb[:12]))

    # indices first: their latest trading date marks how fresh stock caches must be
    idx = {}
    latest_idx_date = None
    import datetime as _dt
    for sym, name in INDICES.items():
        ch = curl(f'https://query2.finance.yahoo.com/v8/finance/chart/{sym.replace("^", "%5E")}?range=3y&interval=1d')
        try:
            cj = json.loads(ch); assert cj['chart']['result']
            idx[sym] = {'name': name, 'chart': cj}
            if sym == '^NSEI':
                ts = cj['chart']['result'][0]['timestamp']
                latest_idx_date = _dt.datetime.utcfromtimestamp(ts[-1]).date()
            print('index ok', sym)
        except Exception:
            print('index FAIL', sym)
        time.sleep(0.4)
    json.dump(idx, open(os.path.join(OUT, '_indices.json'), 'w'))
    print('latest index close:', latest_idx_date)

    def cache_date(fp):
        try:
            ts = json.load(open(fp))['chart']['chart']['result'][0]['timestamp']
            return _dt.datetime.utcfromtimestamp(ts[-1]).date()
        except Exception:
            return None

    fails = []
    todo = [s + '.NS' for s in STOCKS]
    for i, sym in enumerate(todo):
        f = os.path.join(OUT, sym.replace('.NS', '') + '.json')
        if os.path.exists(f) and os.path.getsize(f) > 500:
            cd = cache_date(f)
            if cd is not None and latest_idx_date is not None and cd >= latest_idx_date:
                continue
            if cd is not None and latest_idx_date is None and (  # no index ref: reuse if < 5 days old
                    (_dt.date.today() - cd).days < 5):
                continue
        ch = curl(f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?range=3y&interval=1d&events=div,splits')
        try:
            cj = json.loads(ch); assert cj['chart']['result']
        except Exception:
            fails.append(sym); print('chart FAIL', sym); continue
        qs = curl(f'https://query2.finance.yahoo.com/v10/finance/quoteSummary/{sym}'
                  f'?modules=defaultKeyStatistics,summaryDetail,financialData,price&crumb={crumb}', cookie=jar)
        try:
            qj = json.loads(qs)
        except Exception:
            qj = {}
        json.dump({'chart': cj, 'qs': qj}, open(f, 'w'))
        if i % 10 == 0: print('done', i, sym, flush=True)
        time.sleep(0.5)
    print('fails:', fails)

if __name__ == '__main__':
    main()
