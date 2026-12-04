#!/usr/bin/env python3
"""Compute stock metrics + market snapshot + sector outlook from raw Yahoo data."""
import json, os, math, datetime, bisect
from collections import defaultdict

import os as _os
P = _os.path.dirname(_os.path.abspath(__file__))
SITE = P + '/../data'
RF = 0.065

SECTOR_MAP = {
 'RELIANCE':'Energy','ONGC':'Energy','BPCL':'Energy','IOC':'Energy','GAIL':'Energy','HINDPETRO':'Energy','ADANIGREEN':'Energy','TATAPOWER':'Energy','TORNTPOWER':'Energy','COALINDIA':'Energy','ADANIENT':'Infra','ADANIPORTS':'Infra',
 'TCS':'IT','INFY':'IT','HCLTECH':'IT','WIPRO':'IT','TECHM':'IT','LTM':'IT',
 'HDFCBANK':'Banking','ICICIBANK':'Banking','SBIN':'Banking','KOTAKBANK':'Banking','AXISBANK':'Banking','INDUSINDBK':'Banking','BANDHANBNK':'Banking','FEDERALBNK':'Banking','IDFCFIRSTB':'Banking','AUBANK':'Banking',
 'BAJFINANCE':'Financials','BAJAJFINSV':'Financials','SHRIRAMFIN':'Financials','CHOLAFIN':'Financials','PFC':'Financials','RECLTD':'Financials','SBICARD':'Financials','MUTHOOTFIN':'Financials','HDFCLIFE':'Financials','SBILIFE':'Financials','ICICIPRULI':'Financials','ICICIGI':'Financials','HDFCAMC':'Financials','NAUKRI':'IT',
 'MARUTI':'Auto','TMPV':'Auto','M&M':'Auto','BAJAJ-AUTO':'Auto','EICHERMOT':'Auto','HEROMOTOCO':'Auto',
 'SUNPHARMA':'Pharma','CIPLA':'Pharma','DRREDDY':'Pharma','DIVISLAB':'Pharma','ZYDUSLIFE':'Pharma','LUPIN':'Pharma','AUROPHARMA':'Pharma','ALKEM':'Pharma','APOLLOHOSP':'Pharma',
 'HINDUNILVR':'FMCG','ITC':'FMCG','NESTLEIND':'FMCG','BRITANNIA':'FMCG','TATACONSUM':'FMCG','GODREJCP':'FMCG','MARICO':'FMCG','DABUR':'FMCG','COLPAL':'FMCG','VOLTAS':'FMCG','HAVELLS':'FMCG',
 'TATASTEEL':'Metal','JSWSTEEL':'Metal','HINDZINC':'Metal','VEDL':'Metal',
 'ASIANPAINT':'Consumer','PIDILITIND':'Consumer','BERGEPAINT':'Consumer','DMART':'Consumer','TITAN':'Consumer','TRENT':'Consumer','ETERNAL':'Consumer','INDIGO':'Consumer','IRCTC':'Consumer',
 'ULTRACEMCO':'Infra','AMBUJACEM':'Infra','ACC':'Infra','SHREECEM':'Infra','GRASIM':'Infra','LT':'Infra','SIEMENS':'Infra','ABB':'Infra','BOSCHLTD':'Infra','CUMMINSIND':'Infra','POLYCAB':'Infra','DLF':'Realty','CONCOR':'Infra','UPL':'Pharma',
}

def daily_rets(s): return [s[i]/s[i-1]-1 for i in range(1,len(s)) if s[i-1]>0]
def ann_vol(r):
    n=len(r)
    if n<30: return None
    m=sum(r)/n; return math.sqrt(sum((x-m)**2 for x in r)/(n-1))*math.sqrt(252)
def pct_ranks(vals):
    good=sorted(v for _,v in vals if v is not None); out={}
    for k,v in vals:
        if v is None: out[k]=None
        elif len(good)>1: out[k]=100.0*bisect.bisect_left(good,v)/(len(good)-1)
        else: out[k]=50.0
    return out
def r(x,nd=3): return None if x is None else round(x,nd)

def closes(raw):
    cj=raw['chart']
    res=(cj['chart'] if 'chart' in cj else cj)['result'][0]
    ts=res['timestamp']
    try: cl=res['indicators']['adjclose'][0]['adjclose']
    except Exception: cl=res['indicators']['quote'][0]['close']
    return sorted((t,c) for t,c in zip(ts,cl) if c), res['meta']

def ret(cl,days):
    if len(cl)<days+1: return None
    return cl[-1][1]/cl[-1-days][1]-1

def index_metrics(cl):
    last=cl[-1][1]
    r1d=cl[-1][1]/cl[-2][1]-1 if len(cl)>1 else None
    hi52=max(c for _,c in cl[-252:])
    ma200=sum(c for _,c in cl[-200:])/200 if len(cl)>=200 else None
    return {'price':round(last,2),'r1d':r(r1d,4),'r1m':r(ret(cl,21),4),'r3m':r(ret(cl,63),4),
            'r6m':r(ret(cl,126),4),'r1y':r(ret(cl,252),4),
            'dist52w':r(last/hi52-1,4),'aboveMA200': (ma200 is not None and last>ma200),
            'vol1y':r(ann_vol(daily_rets([c for _,c in cl[-252:]]))),
            'spark':[round(c,1) for _,c in cl[-30:]]}

idxj=json.load(open(f'{P}/stocks_raw/_indices.json'))
indices={sym: index_metrics(closes(v['chart'])[0])|{'name':v['name']} for sym,v in idxj.items()}
nifty=indices.get('^NSEI',{})

# sector outlook
sectors={}
newsj=json.load(open(f'{P}/news_raw.json')) if os.path.exists(f'{P}/news_raw.json') else {'items':[]}
sent_by_sector=defaultdict(list)
for it in newsj['items']:
    for s in it.get('sectors',[]): sent_by_sector[s].append(it['sent'])
SEC_IDX={'IT':'^CNXIT','Banking':'^CNXBANK','Auto':'^CNXAUTO','Pharma':'^CNXPHARMA','FMCG':'^CNXFMCG',
 'Metal':'^CNXMETAL','Energy':'^CNXENERGY','Realty':'^CNXREALTY','Infra':'^CNXINFRA','Financials':'^CNXFIN'}
sec_rows=[]
for sec,sym in SEC_IDX.items():
    if sym not in indices: continue
    m=indices[sym]
    sent=sent_by_sector.get(sec)
    sec_rows.append({'sector':sec, **{k:m[k] for k in ['r1m','r3m','r6m','r1y','dist52w','aboveMA200','vol1y','spark']},
        'rs3m': r((m['r3m'] or 0)-(nifty.get('r3m') or 0),4) if m['r3m'] is not None else None,
        'sent': round(sum(sent)/len(sent),2) if sent else 0, 'newsN': len(sent) if sent else 0})
pr3=pct_ranks([(s['sector'],s['r3m']) for s in sec_rows]); pr6=pct_ranks([(s['sector'],s['r6m']) for s in sec_rows])
prs=pct_ranks([(s['sector'],s['rs3m']) for s in sec_rows]); prv=pct_ranks([(s['sector'],s['vol1y']) for s in sec_rows])
for s in sec_rows:
    mom=.5*(pr3[s['sector']] or 50)+.5*(pr6[s['sector']] or 50)
    trend=100 if s['aboveMA200'] else 0
    sentpct=50+max(-50,min(50,s['sent']*10)) if s['newsN'] else 50
    s['score']=round(.45*mom+.25*(prs[s['sector']] or 50)+.15*trend+.05*(100-(prv[s['sector']] or 50))+.10*sentpct,1)
    s['outlook']= 'Strong' if s['score']>=65 else 'Positive' if s['score']>=52 else 'Neutral' if s['score']>=40 else 'Cautious'
sec_rows.sort(key=lambda x:-x['score'])
json.dump({'asof':datetime.date.today().isoformat(),'nifty3m':nifty.get('r3m'),'sectors':sec_rows},open(f'{SITE}/sectors.json','w'))

# market snapshot
market={'asof':datetime.date.today().isoformat(),
 'nifty':indices.get('^NSEI'),'sensex':indices.get('^BSESN'),'midcap':indices.get('^NSEMDCP50'),
 'breadth':None}
json.dump(market,open(f'{SITE}/market.json','w'))

# stocks
stocks=[]
for f in os.listdir(f'{P}/stocks_raw'):
    if f.startswith('_') or not f.endswith('.json'): continue
    try: raw=json.load(open(f'{P}/stocks_raw/{f}'))
    except Exception: continue
    sym=f[:-5]
    try: cl,meta=closes(raw)
    except Exception: continue
    if len(cl)<260: continue
    last=cl[-1][1]
    r3=daily_rets([c for _,c in cl[-252:]])
    hi52=max(c for _,c in cl[-252:])
    ma200=sum(c for _,c in cl[-200:])/200
    # beta vs nifty weekly
    beta=None
    if '^NSEI' in idxj:
        icl=closes(idxj['^NSEI']['chart'])[0]
        iw=[icl[i][1]/icl[i-5][1]-1 for i in range(5,len(icl),5)]
        sw=[cl[i][1]/cl[i-5][1]-1 for i in range(5,len(cl),5)]
        n=min(len(iw),len(sw))
        if n>30:
            a,b=iw[-n:],sw[-n:]
            ma=sum(a)/n; mb=sum(b)/n
            cov=sum((x-ma)*(y-mb) for x,y in zip(a,b))/n
            var=sum((x-ma)**2 for x in a)/n
            beta=cov/var if var else None
    q={}
    try: q=raw['qs']['quoteSummary']['result'][0]
    except Exception: pass
    def g(grp,key):
        v=(q.get(grp) or {}).get(key)
        return v.get('raw') if isinstance(v,dict) else None
    rec={'sym':sym,'name':(g('price','longName') or sym),'sector':SECTOR_MAP.get(sym,'Other'),
      'price':round(last,2),'mcap':g('summaryDetail','marketCap') or g('price','marketCap'),
      'pe':r(g('summaryDetail','trailingPE'),1),'fpe':r(g('summaryDetail','forwardPE'),1),
      'pb':r(g('defaultKeyStatistics','priceToBook'),1),'roe':r(g('financialData','returnOnEquity')),
      'de':r(g('financialData','debtToEquity'),1),'margin':r(g('financialData','profitMargins')),
      'eg':r(g('financialData','earningsGrowth')),'dy':r(g('summaryDetail','dividendYield')),
      'r1m':r(ret(cl,21),4),'r3m':r(ret(cl,63),4),'r6m':r(ret(cl,126),4),'r12m':r(ret(cl,252),4),
      'mom121':r((cl[-22][1]/cl[-252][1]-1) if len(cl)>=252 else None,4),
      'vol':r(ann_vol(r3)),'dist52w':r(last/hi52-1,4),'aboveMA200':last>ma200,
      'beta':r(beta,2),'spark':[round(c,1) for _,c in cl[-30:]],
      'asof':datetime.date.fromtimestamp(cl[-1][0]).isoformat()}
    stocks.append(rec)
# score
mom=pct_ranks([(s['sym'],s['mom121']) for s in stocks]); r3p=pct_ranks([(s['sym'],s['r3m']) for s in stocks])
roe=pct_ranks([(s['sym'],s['roe']) for s in stocks]); mg=pct_ranks([(s['sym'],s['margin']) for s in stocks])
de=pct_ranks([(s['sym'],s['de']) for s in stocks]); pe=pct_ranks([(s['sym'],s['pe']) for s in stocks])
pb=pct_ranks([(s['sym'],s['pb']) for s in stocks]); vl=pct_ranks([(s['sym'],s['vol']) for s in stocks])
for s in stocks:
    parts=[]
    m_= None if mom[s['sym']] is None else .6*mom[s['sym']]+.4*(r3p[s['sym']] or 50)
    if m_ is not None: parts.append((m_,.40))
    q_=[x for x in [roe[s['sym']],mg[s['sym']],None if de[s['sym']] is None else 100-de[s['sym']]] if x is not None]
    if q_: parts.append((sum(q_)/len(q_),.30))
    v_=[x for x in [None if pe[s['sym']] is None else 100-pe[s['sym']],None if pb[s['sym']] is None else 100-pb[s['sym']]] if x is not None]
    if v_: parts.append((sum(v_)/len(v_),.15))
    t_=.5*(100 if s['aboveMA200'] else 0)+.5*(100-(vl[s['sym']] or 50)); parts.append((t_,.15))
    tw=sum(w for _,w in parts); s['score']=round(sum(v*w for v,w in parts)/tw,1)
stocks.sort(key=lambda x:-x['score'])
close_dates=[s['closeDate'] for s in stocks if s.get('closeDate')]
json.dump({'asof':datetime.date.today().isoformat(),'closeDate':max((s['asof'] for s in stocks), default=None),'stocks':stocks},open(f'{SITE}/stocks.json','w'))
print('stocks kept',len(stocks),'| sectors',len(sec_rows))
