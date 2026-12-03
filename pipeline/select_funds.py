#!/usr/bin/env python3
"""Select the mutual fund universe for WealthLens from the MFAPI scheme list.
Curated popular funds first per category, then fill by scheme code."""
import json, re, sys

import os
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)),'mf-all.json')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),'funds_plan.json')

CATS = {
  'large_cap': {
    'label': 'Large Cap',
    'rx': r'(large\s?cap|bluechip|top 100|frontline)',
    'curated': ['icici prudential bluechip', 'sbi bluechip', 'mirae asset large cap',
      'axis bluechip', 'kotak bluechip', 'nippon india large cap', 'hdfc top 100',
      'uti large cap', 'baroda bnp paribas large cap', 'canara robeco bluechip',
      'edelweiss large cap', 'tata large cap', 'hsbc large cap', 'invesco india largecap',
      'franklin india bluechip', 'dsp top 100', 'sundaram large cap', 'jm large cap',
      'bandhan large cap', 'lic mf large cap']},
  'flexi_cap': {
    'label': 'Flexi & Multi Cap',
    'rx': r'(flexi\s?cap|multi\s?cap|multicap|focused)',
    'curated': ['parag parikh flexi cap', 'hdfc flexi cap', 'quant flexi cap',
      'jm flexicap', 'uti flexi cap', 'kotak flexicap', 'motilal oswal flexi cap',
      'nippon india multi cap', 'quant multi cap', 'hdfc multi cap', 'sbi multicap',
      'invesco india multicap', 'mahindra manulife multi cap', 'dsp flexi cap',
      'franklin india flexi cap', 'axis flexi cap', 'sbi focused equity',
      'motilal oswal focused', 'icici prudential focused equity', 'mirae asset focused']},
  'mid_cap': {
    'label': 'Mid Cap',
    'rx': r'mid\s?cap|midcap',
    'curated': ['motilal oswal midcap', 'hdfc mid-cap opportunities', 'kotak emerging equity',
      'nippon india growth', 'edelweiss mid cap', 'pgim india midcap opportunities',
      'sbi magnum midcap', 'quant mid cap', 'mirae asset midcap', 'axis midcap',
      'icici prudential midcap', 'hsbc midcap', 'tata mid cap', 'invesco india midcap',
      'mahindra manulife mid cap', 'dsp midcap', 'franklin india prima', 'sundaram mid cap']},
  'small_cap': {
    'label': 'Small Cap',
    'rx': r'small\s?cap|smallcap',
    'curated': ['nippon india small cap', 'quant small cap', 'sbi small cap',
      'hdfc small cap', 'motilal oswal small cap', 'axis small cap', 'kotak small cap',
      'hsbc small cap', 'bandhan small cap', 'icici prudential smallcap',
      'tata small cap', 'edelweiss small cap', 'canara robeco small cap',
      'franklin india smaller companies', 'dsp small cap', 'invesco india smallcap',
      'sundaram small cap', 'uti small cap']},
  'elss': {
    'label': 'ELSS (Tax Saver)',
    'rx': r'elss|tax saver|long term equity|tax plan',
    'curated': ['axis elss', 'mirae asset elss', 'quant elss', 'sbi long term equity',
      'hdfc elss', 'kotak elss', 'motilal oswal elss', 'dsp tax saver',
      'parag parikh elss', 'icici prudential elss', 'franklin india elss',
      'nippon india elss', 'tata elss', 'hsbc elss', 'canara robeco elss',
      'invesco india elss', 'mahindra manulife elss', 'bandhan elss']},
  'hybrid': {
    'label': 'Hybrid & Balanced Advantage',
    'rx': r'(balanced advantage|aggressive hybrid|equity hybrid|hybrid equity|equity & debt|equity and debt|dynamic asset)',
    'curated': ['icici prudential balanced advantage', 'hdfc balanced advantage',
      'sbi balanced advantage', 'kotak balanced advantage', 'edelweiss balanced advantage',
      'hdfc hybrid equity', 'sbi equity hybrid', 'icici prudential equity & debt',
      'nippon india balanced advantage', 'tata balanced advantage', 'axis balanced advantage',
      'mirae asset balanced advantage', 'motilal oswal balanced advantage',
      'dsp dynamic asset allocation', 'franklin india balanced advantage']},
  'index': {
    'label': 'Index Funds (Nifty 50)',
    'rx': r'(index).*(nifty 50|nifty50)|(nifty 50|nifty50).*(index)',
    'curated': ['uti nifty 50 index', 'hdfc index fund nifty 50', 'icici prudential nifty 50 index',
      'sbi nifty index', 'nippon india index fund - nifty 50', 'motilal oswal nifty 50 index',
      'tata index fund nifty 50', 'bandhan nifty 50 index', 'dsp nifty 50 index',
      'franklin india nifty 50 index', 'tata nifty 50 index']},
}

def norm(s): return re.sub(r'\s+', ' ', s.lower()).strip()

def main():
    d = json.load(open(RAW))
    dg = [s for s in d if re.search(r'direct', s['schemeName'], re.I)
          and re.search(r'growth', s['schemeName'], re.I)
          and not re.search(r'idcw|dividend|bonus|weekly|monthly|quarterly|annual', s['schemeName'], re.I)]
    plan, used = [], set()
    for cat, cfg in CATS.items():
        rx = re.compile(cfg['rx'], re.I)
        pool = [s for s in dg if rx.search(s['schemeName'])]
        if cat != 'index':
            pool = [s for s in pool if not re.search(r'index fund|etf', s['schemeName'], re.I)]
        picked = []
        for cur in cfg['curated']:
            for s in pool:
                if s['schemeCode'] in used: continue
                if norm(cur) in norm(s['schemeName']):
                    picked.append((s, True)); used.add(s['schemeCode']); break
        for s in pool:  # fill to 22
            if len(picked) >= 22: break
            if s['schemeCode'] in used: continue
            picked.append((s, False)); used.add(s['schemeCode'])
        for s, cur in picked[:22]:
            plan.append({'code': s['schemeCode'], 'name': s['schemeName'],
                         'category': cat, 'curated': cur})
    json.dump(plan, open(OUT, 'w'), indent=1)
    from collections import Counter
    print(json.dumps(Counter(p['category'] for p in plan), indent=0))
    print('total', len(plan))

if __name__ == '__main__':
    main()
