"""Reproducible interim estimate for the reviewed Nov 30 supplement only.

A new supplement may give us a NAV without the issuance/repurchase history
needed to infer shares. Exact reconciliations always take precedence.
"""
import datetime as dt
import json
import re
import baseline
import reports
from decimal import Decimal as D

URL='https://www.sec.gov/Archives/edgar/data/1867090/000121390026129744/ea0315502-01_424b3.htm'
PERIOD='2026-11-30'
FILED='2026-12-15'
require=baseline.require


def read(body,plain,prior):
    text=plain(body)
    fact=reports.notice(text,dt.date.fromisoformat(FILED),URL)
    require(fact and fact['date']==PERIOD and fact['nav']==26.34,'unverified monthly NAV')
    require('FUNDRISE INNOVATION FUND, LLC' in text and 'Supplement dated December 15, 2026' in text,
            'wrong issuer or filing')
    require(prior['date']==baseline.START and prior['shares']==36247380 and
            prior['reportAcc']=='0001999371-26-026416','wrong opening share count')
    sale=re.findall(r'From October 1, 2026 through November 30, 2026, the Fund sold a total of ([\d,]+) Common Shares',text)
    require(sale==['226,435'],'unverified issuance')
    issued=int(sale[0].replace(',',''))
    shares=prior['shares']+issued
    require('On December 14, 2026, the Board of Directors approved an open-market share repurchase program' in text
            and 'beginning December 14, 2026, and ending December 13, 2027, up to 10% of its Common Shares' in text
            and 'does not obligate the Fund to repurchase' in text,'unverified authorization')
    program=dict(start='2026-12-14',end='2027-12-13',limit=10,url=URL)
    rows=[[plain(c) for c in re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.I|re.S) if plain(c)]
          for row in re.findall(r'<tr\b.*?</tr>',body,re.I|re.S)]
    require('Value as of November 30, 2026 ( amount in thousands )' in rows[0]
            and 'ECONOMIC EXPOSURE (As of November 30, 2026)' in text,'wrong table date or units')
    stop=rows.index(['Total','100.0','%'])
    amounts={k:0 for k in baseline.NAMES}
    gross=0
    seen=set()
    for row in rows[1:stop]:
        require(row[-4]=='$' and row[-1]=='%' and row[0] not in seen,'invalid or duplicate position')
        seen.add(row[0])
        value=int(row[-3].replace(',',''))*1000
        gross+=value
        name=re.sub(r' \(\d+\)$','',row[0].split(' - ')[0])
        for key,names in baseline.NAMES.items():
            if name in names:
                amounts[key]+=value
    require(gross==1120503000 and len(seen)==54,'incomplete investment schedule')
    weights={re.sub(r' \(\d+\)$','',row[0]):D(row[-2]) for row in rows[stop+2:-1]}
    require(rows[-1]==['Total Investments','100.0','%'] and len(weights)==14 and sum(weights.values())==D('99.8'),
            'incomplete economic exposure')
    oai=round(gross*weights['OpenAI Group PBC']/100)
    require(0<oai<=amounts['oai'],'OpenAI exceeds the mixed vehicle')
    amounts['oai']=oai
    for key,name in dict(ant='Anthropic PBC',spcx='Space Exploration Technologies Corp.',db='Databricks, Inc.',
                         ramp='Ramp Business Corp.',anduril='Anduril Industries, Inc.',flock='Flock Group, Inc.').items():
        require(abs(D(amounts[key])*100/gross-weights[name])<=D('.051'),'issuer exposure mismatch '+key)
    net=float(D(str(fact['nav']))*shares)
    return fact,program,dict(date=PERIOD,nav=fact['nav'],net=net,shares=shares,holdings=amounts,
             lines=len(seen),investments=gross,interim=True,issued=issued,prior=baseline.FIRST,
             reportUrl=URL,reportFiled=FILED,reportAcc='0001213900-26-129744')


def install(state,body,plain,price):
    prior=state['baselines'][baseline.FIRST]
    fact,program,record=read(body,plain,prior)
    current=state['baselines'][state['active']]
    require(state['official']['date']<=PERIOD and (state['official']['date']!=PERIOD or state['official']==fact),
            'newer or conflicting NAV')
    if current['date']<PERIOD:
        baseline.activate(state,record,price)
    state.update(official=fact,buyback=program)
    state['defaults']=baseline.delta_defaults(state,state['baselines'][state['active']])


if __name__=='__main__':
    import sys
    import refresh as r
    code=r.APP.read_text()
    state=json.loads(r.PAT.search(code)[0])
    body=r.Path(sys.argv[1]).read_text()
    install(state,body,r.plain,r.period_close)
    print(state['baselines'][state['active']])
    if '--apply' in sys.argv:
        r.APP.write_text(r.PAT.sub(lambda _:json.dumps(state,indent=2,allow_nan=False),code,count=1))
