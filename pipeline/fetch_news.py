#!/usr/bin/env python3
"""Fetch market news from free public RSS feeds, tag by sector/stock/AMC keywords,
score headline sentiment with a transparent lexicon. Output news.json"""
import json, re, subprocess, time, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEEDS = {
  'Economic Times Markets': 'https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms',
  'Moneycontrol Markets': 'https://www.moneycontrol.com/rss/marketreports.xml',
  'Moneycontrol Latest': 'https://www.moneycontrol.com/rss/latestnews.xml',
  'Mint Markets': 'https://www.livemint.com/rss/markets',
  'Hindu BusinessLine Markets': 'https://www.thehindubusinessline.com/markets/feeder/default.rss',
}
POS = set('rally rallies surge surges soar soars jump jumps gain gains rise rises record high beat beats upbeat growth upgrade upgrades bullish profit profits strong rebound recover recovers buy boost boosts outperform expansion dividend positive robust breakout'.split())
NEG = set('fall falls fell slump slumps crash crashes drop drops decline declines plunge plunges weak loss losses miss misses downgrade downgrades bearish sell selloff slump concern concerns risk risks negative warning crisis cut cuts fraud default inflation fear fears'.split())

SECTOR_KW = {
  'IT': ['it stocks', 'infosys', 'tcs', 'wipro', 'hcl tech', 'tech mahindra', 'it index', 'nifty it', 'technology stocks'],
  'Banking': ['bank', 'hdfc bank', 'icici bank', 'sbi', 'kotak', 'axis bank', 'nifty bank', 'nbfc', 'lenders'],
  'Auto': ['auto', 'maruti', 'tata motors', 'mahindra', 'bajaj auto', 'eicher', 'hero motocorp', 'vehicle', 'car sales'],
  'Pharma': ['pharma', 'sun pharma', 'cipla', 'dr reddy', 'lupin', 'zydus', 'healthcare', 'drug'],
  'FMCG': ['fmcg', 'hindustan unilever', 'itc', 'nestle', 'dabur', 'marico', 'colgate', 'britannia', 'consumer goods'],
  'Metal': ['metal', 'steel', 'tata steel', 'jsw steel', 'hindalco', 'vedanta', 'aluminium', 'copper'],
  'Energy': ['oil', 'energy', 'ongc', 'reliance', 'bpcl', 'ioc', 'gail', 'crude', 'power'],
  'Realty': ['realty', 'real estate', 'dlf', 'godrej properties', 'oberoi', 'housing', 'property'],
  'Infra': ['infra', 'larsen', 'l&t', 'construction', 'cement', 'ultratech', 'capex', 'railways', 'defence', 'defense'],
}
STOCK_KW = {
  'RELIANCE': ['reliance industries', 'reliance'], 'TCS': ['tcs', 'tata consultancy'],
  'HDFCBANK': ['hdfc bank'], 'ICICIBANK': ['icici bank'], 'INFY': ['infosys'],
  'SBIN': ['sbi', 'state bank'], 'BHARTIARTL': ['bharti airtel', 'airtel'],
  'ITC': ['itc'], 'LT': ['larsen', 'l&t'], 'TMPV': ['tata motors'],
  'MARUTI': ['maruti'], 'SUNPHARMA': ['sun pharma'], 'TITAN': ['titan'],
  'ADANIENT': ['adani enterprises', 'adani'], 'TATASTEEL': ['tata steel'],
  'JSWSTEEL': ['jsw steel'], 'ETERNAL': ['zomato', 'eternal'], 'DMART': ['dmart', 'avenue supermarts'],
  'HAL': ['hal', 'hindustan aeronautics'],
}

def clean(t): return re.sub(r'<[^>]+>', '', t or '').strip()

def fetch(url):
    r = subprocess.run(['curl', '-sS', '--max-time', '20', '-A', 'Mozilla/5.0', url],
                       capture_output=True, text=True)
    return r.stdout

def main():
    items = []
    for src, url in FEEDS.items():
        try:
            root = ET.fromstring(fetch(url))
        except Exception as e:
            print('feed FAIL', src, e); continue
        n = 0
        for it in root.iter('item'):
            title = clean(it.findtext('title'))
            link = clean(it.findtext('link'))
            pub = it.findtext('pubDate') or it.findtext('date') or ''
            try: ts = parsedate_to_datetime(pub).isoformat()
            except Exception: ts = pub
            if title:
                items.append({'src': src, 'title': title, 'url': link, 'ts': ts})
                n += 1
        print('feed ok', src, n)
    # tag + sentiment
    for it in items:
        t = it['title'].lower()
        words = set(re.findall(r"[a-z']+", t))
        it['sent'] = (len(words & POS) - len(words & NEG))
        it['sectors'] = [s for s, kws in SECTOR_KW.items() if any(k in t for k in kws)]
        it['stocks'] = [s for s, kws in STOCK_KW.items() if any(k in t for k in kws)]
    items.sort(key=lambda x: x['ts'], reverse=True)
    seen, ded = set(), []
    for it in items:
        k = re.sub(r'\W+', '', it['title'].lower())[:60]
        if k in seen: continue
        seen.add(k); ded.append(it)
    json.dump({'items': ded[:120]}, open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'news_raw.json'), 'w'), indent=1)
    print('total kept', len(ded[:120]))

if __name__ == '__main__':
    main()
