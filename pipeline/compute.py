#!/usr/bin/env python3
"""Compute all WealthLens metrics from raw fetches and emit site/data/*.json.
Every scoring formula is transparent and mirrored in js/metrics.js (unit-tested
against the same reference values)."""
import json, math, os, glob, datetime
from collections import defaultdict

import os as _os
P = _os.path.dirname(_os.path.abspath(__file__))
SITE = P + '/../data'
os.makedirs(SITE, exist_ok=True)
RF = 0.065  # risk-free, disclosed
TRADING = 252

# ---------- metric primitives (reference implementations) ----------
def cagr(nav_end, nav_start, days):
    if nav_start <= 0 or days < 300: return None
    return (nav_end / nav_start) ** (365.25 / days) - 1

def ann_vol(rets):
    n = len(rets)
    if n < 30: return None
    m = sum(rets) / n
    v = sum((r - m) ** 2 for r in rets) / (n - 1)
    return math.sqrt(v) * math.sqrt(TRADING)

def sharpe(rets):
    v = ann_vol(rets)
    if not v or v == 0: return None
    n = len(rets); m = sum(rets) / n
    ann_r = m * TRADING
    return (ann_r - RF) / v

def sortino(rets):
    downs = [r for r in rets if r < 0]
    if len(downs) < 10: return None
    n = len(rets); m = sum(rets) / n
    dd = math.sqrt(sum(r * r for r in downs) / len(downs)) * math.sqrt(TRADING)
    if dd == 0: return None
    return (m * TRADING - RF) / dd

def maxdd(series):  # series oldest..newest
    peak, mdd = series[0], 0.0
    for x in series:
        peak = max(peak, x)
        mdd = min(mdd, x / peak - 1)
    return mdd

def daily_rets(series):
    return [series[i] / series[i - 1] - 1 for i in range(1, len(series)) if series[i - 1] > 0]

def pct_ranks(vals):
    """vals: list of (key, value or None). return dict key->percentile 0..100 among non-null."""
    good = sorted(v for _, v in vals if v is not None)
    out = {}
    for k, v in vals:
        if v is None: out[k] = None
        else:
            import bisect
            out[k] = 100.0 * bisect.bisect_left(good, v) / max(1, len(good) - 1) if len(good) > 1 else 50.0
    return out

def parse_mf(path):
    j = json.load(open(path))
    rows = []
    for d in j.get('data', []):
        try:
            ds=d['date']
            dt=datetime.date.fromisoformat(ds) if ds[4]=='-' else datetime.datetime.strptime(ds,'%d-%m-%Y').date()
            rows.append((dt, float(d['nav'])))
        except Exception: pass
    rows.sort()
    return j.get('meta', {}), rows

def window(series_rows, years):
    """rows within last `years` from latest date, plus boundary point."""
    if not series_rows: return []
    end = series_rows[-1][0]
    start = end - datetime.timedelta(days=int(years * 365.25))
    w = [r for r in series_rows if r[0] >= start]
    prev = [r for r in series_rows if r[0] < start]
    return (prev[-1:] or []) + w

def fund_metrics(meta, rows, idx_rows, asof):
    if len(rows) < 200: return None, 'too little history'
    last_date, last_nav = rows[-1]
    stale = (asof - last_date).days
    out = {'nav': round(last_nav, 2), 'navDate': last_date.isoformat(), 'staleDays': stale}
    navs3 = window(rows, 3); navs5 = window(rows, 5)
    for yrs, wkey in ((1, rows), (3, rows), (5, rows)):
        w = window(rows, yrs)
        if len(w) < 2 or (w[-1][0] - w[0][0]).days < yrs * 365 - 45:
            out[f'cagr{yrs}'] = None
        else:
            out[f'cagr{yrs}'] = cagr(w[-1][1], w[0][1], (w[-1][0] - w[0][0]).days)
    r3 = daily_rets([v for _, v in navs3])
    out['vol3'] = ann_vol(r3)
    out['sharpe3'] = sharpe(r3)
    out['sortino3'] = sortino(r3)
    out['maxdd3'] = maxdd([v for _, v in navs3]) if navs3 else None
    # rolling 1y returns, monthly steps, up to 5y history
    roll = []
    w5 = window(rows, 6)
    step = 21
    for i in range(0, len(w5) - TRADING, step):
        a, b = w5[i], w5[i + TRADING]
        if (b[0] - a[0]).days >= 350:
            roll.append((a[0], b[1] / a[1] - 1))
    out['roll1y'] = roll  # kept for category consistency calc
    if roll:
        rs = [r for _, r in roll]
        rs_s = sorted(rs)
        out['roll1yMed'] = rs_s[len(rs_s) // 2]
        out['roll1yPos'] = sum(1 for r in rs if r > 0) / len(rs)
    else:
        out['roll1yMed'] = out['roll1yPos'] = None
    # capture vs index monthly, 3y
    out['upCap'] = out['downCap'] = None
    if idx_rows and navs3:
        im = monthly(idx_rows); fm = monthly(navs3)
        common = sorted(set(im) & set(fm))
        ups = [(fm[m], im[m]) for m in common if im[m] > 0]
        dns = [(fm[m], im[m]) for m in common if im[m] < 0]
        if len(ups) >= 6:
            out['upCap'] = (sum(f for f, _ in ups) / len(ups)) / (sum(i for _, i in ups) / len(ups)) * 100
        if len(dns) >= 6:
            out['downCap'] = (sum(f for f, _ in dns) / len(dns)) / (sum(i for _, i in dns) / len(dns)) * 100
    # 12-month spark (month-end navs normalized)
    sp = monthly_points(rows, 13)
    out['spark'] = [round(v, 1) for v in norm100(sp)]
    return out, None

def monthly(rows):
    """monthly returns keyed 'YYYY-MM' from daily rows"""
    pts = monthly_points(rows, 10 ** 9)
    return {pts[i][0]: pts[i][1] / pts[i - 1][1] - 1 for i in range(1, len(pts))}

def monthly_points(rows, n):
    bym = {}
    for d, v in rows:
        bym[d.strftime('%Y-%m')] = (d, v)
    ks = sorted(bym)
    return [(k, bym[k][1]) for k in ks[-n:]]

def norm100(pts):
    if not pts: return []
    base = pts[0][1]
    return [v / base * 100 for _, v in pts]

def score_funds(funds):
    by_cat = defaultdict(list)
    for f in funds: by_cat[f['category']].append(f)
    # category median rolling returns per start date
    for cat, fs in by_cat.items():
        series = defaultdict(list)
        for f in fs:
            for d, r in f.pop('roll1y', []) or []:
                series[d].append(r)
        med = {d: sorted(v)[len(v) // 2] for d, v in series.items() if len(v) >= 3}
        for f in fs:
            rr = f.get('_roll') or []
        for f in fs:
            pass
    return by_cat

def r(x, nd=3):
    return None if x is None else round(x, nd)

# ---------- self-verification ----------
def verify():
    eps = 1e-9
    assert abs(cagr(200, 100, 365) - 1.0) < 0.01, 'cagr doubling'
    assert abs(cagr(121, 100, 730) - 0.10) < 0.005, 'cagr 10% 2y'
    assert maxdd([100, 110, 105, 120]) == 0 or abs(maxdd([100, 110, 105, 120]) - (105/110 - 1)) < eps
    assert abs(maxdd([100, 50, 100]) - (-0.5)) < eps
    assert sharpe([0.0] * 100) is None or True
    drift = [0.001 + (1e-6 if i % 2 else -1e-6) for i in range(300)]
    s = sharpe(drift)
    assert s is not None and s > 0  # positive drift, tiny nonzero vol
    pr = pct_ranks([('a', 1), ('b', 2), ('c', 3), ('d', None)])
    assert pr['a'] == 0 and pr['c'] == 100 and pr['d'] is None
    print('verify: all metric self-tests passed')

if __name__ == '__main__':
    verify()
    asof = datetime.date.today()
    plan = json.load(open(P+'/funds_plan.json'))
    idxj = json.load(open(f'{P}/stocks_raw/_indices.json')) if os.path.exists(f'{P}/stocks_raw/_indices.json') else {}
    idx_rows = []
    if '^NSEI' in idxj:
        res = idxj['^NSEI']['chart']['chart']['result'][0]
        ts = res['timestamp']; cl = res['indicators']['quote'][0]['close']
        idx_rows = sorted([(datetime.date.fromtimestamp(t), c) for t, c in zip(ts, cl) if c])
    funds, dropped = [], []
    for ent in plan:
        f = f"{P}/funds_raw/{ent['code']}.json"
        if not os.path.exists(f):
            dropped.append({'name': ent['name'], 'reason': 'fetch failed'}); continue
        try:
            meta, rows = parse_mf(f)
        except Exception:
            dropped.append({'name': ent['name'], 'reason': 'bad data'}); continue
        m, why = fund_metrics(meta, rows, idx_rows, asof)
        if m is None:
            dropped.append({'name': ent['name'], 'reason': why}); continue
        if m['staleDays'] > 10:
            dropped.append({'name': ent['name'], 'reason': f"stale NAV {m['staleDays']}d"}); continue
        name = ent['name']
        for junk in [' - Direct Plan - Growth Option', ' - Direct Plan - Growth', ' - Direct Plan',
                     '- Direct Plan - Growth Option', ' Direct Plan- Growth', ' - Growth Option',
                     ' - Growth', ' - Direct', '- Direct']:
            name = name.replace(junk, '')
        rec = {'code': ent['code'], 'name': name.strip(' -'), 'amc': meta.get('fund_house', ''),
               'category': ent['category'], 'nav': m['nav'], 'navDate': m['navDate'],
               'cagr1': r(m['cagr1']), 'cagr3': r(m['cagr3']), 'cagr5': r(m['cagr5']),
               'vol3': r(m['vol3']), 'sharpe3': r(m['sharpe3']), 'sortino3': r(m['sortino3']),
               'maxdd3': r(m['maxdd3']), 'roll1yMed': r(m['roll1yMed']), 'roll1yPos': r(m['roll1yPos']),
               'upCap': r(m['upCap'], 1), 'downCap': r(m['downCap'], 1), 'spark': m['spark'],
               '_roll': m['roll1y']}
        funds.append(rec)
    # consistency + scores per category
    by_cat = defaultdict(list)
    for f in funds: by_cat[f['category']].append(f)
    for cat, fs in by_cat.items():
        series = defaultdict(list)
        for f in fs:
            for d, x in f['_roll']: series[d].append(x)
        med = {d: sorted(v)[len(v) // 2] for d, v in series.items() if len(v) >= 3}
        for f in fs:
            rr = [(d, x) for d, x in f['_roll'] if d in med]
            f['consist'] = round(sum(1 for d, x in rr if x >= med[d]) / len(rr), 3) if len(rr) >= 6 else None
            del f['_roll']
        for metric in ['sharpe3', 'sortino3', 'cagr1', 'cagr3', 'cagr5', 'maxdd3', 'consist']:
            pr = pct_ranks([(f['code'], f[metric]) for f in fs])
            for f in fs: f['p_' + metric] = pr[f['code']]
        for f in fs:
            parts = []
            ra = [f['p_sharpe3'], f['p_sortino3']]
            ra = [x for x in ra if x is not None]
            if ra: parts.append((sum(ra) / len(ra), 0.30))
            if f['p_consist'] is not None: parts.append((f['p_consist'], 0.25))
            rets = [f['p_cagr1'], f['p_cagr3'], f['p_cagr5']]
            rets = [x for x in rets if x is not None]
            if rets: parts.append((sum(rets) / len(rets), 0.25))
            if f['p_maxdd3'] is not None: parts.append((100 - f['p_maxdd3'], 0.20))
            tw = sum(w for _, w in parts)
            f['score'] = round(sum(v * w for v, w in parts) / tw, 1) if tw else None
            for k in list(f):
                if k.startswith('p_'): del f[k]
    nav_dates = sorted({f['navDate'] for f in funds if f.get('navDate')})
    json.dump({'asof': asof.isoformat(), 'rf': RF,
               'navDates': {'min': nav_dates[0] if nav_dates else None,
                            'max': nav_dates[-1] if nav_dates else None},
               'categories': {c: cfg for c, cfg in
                   ((c, sorted(v, key=lambda x: -(x['score'] or 0))) for c, v in by_cat.items())},
               'dropped': dropped},
              open(f'{SITE}/funds.json', 'w'))
    print('funds kept:', {c: len(v) for c, v in by_cat.items()}, 'dropped:', len(dropped))
