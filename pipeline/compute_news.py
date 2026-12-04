#!/usr/bin/env python3
"""Shape fetched news into news.json: market feed, per-sector, per-stock, sentiment."""
import json, datetime, os as _os
from collections import defaultdict
P = _os.path.dirname(_os.path.abspath(__file__))
SITE=P+'/../data'
raw=json.load(open(f'{P}/news_raw.json'))['items']
mk=[{'src':i['src'],'title':i['title'],'url':i['url'],'ts':i['ts'],'sent':i['sent']} for i in raw[:30]]
sec=defaultdict(list); stk=defaultdict(list)
for i in raw:
    for s in i.get('sectors',[]): sec[s].append({'src':i['src'],'title':i['title'],'url':i['url'],'ts':i['ts'],'sent':i['sent']})
    for s in i.get('stocks',[]): stk[s].append({'src':i['src'],'title':i['title'],'url':i['url'],'ts':i['ts'],'sent':i['sent']})
alls=[i['sent'] for i in raw]
json.dump({'asof':datetime.date.today().isoformat(),
 'marketSent': round(sum(alls)/len(alls),2) if alls else 0,
 'market':mk,
 'sectors':{k:v[:6] for k,v in sec.items()},
 'stocks':{k:v[:4] for k,v in stk.items()}}, open(f'{SITE}/news.json','w'))
print('news items',len(raw),'sectors',list(sec.keys()))
