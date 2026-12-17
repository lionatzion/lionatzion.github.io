"""Match Fundrise financial statements to the same period's complete N-PORT."""
import datetime as dt
import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from decimal import Decimal as D

START='2026-09-30'
FIRST='20261214'  # Public scenario links issued before the first rollover.
PRIVATE=('oai','db','ramp','anduril')
INITIAL={'ant':58.90095,'spcx':150.86,'oai':852,'db':190,'ramp':44,'anduril':90}
NAMES={
 'ant':['SaxeCap Advisors VIII, LP','AI Access 12, LLC','Anthropic PBC','Anthropic, PBC'],
 'spcx':['SP Private Investments XIII, LLC','Space Exploration Technologies Corp.'],
 'db':['AI Growth GRT, LLC','Databricks, Inc.'],
 'anduril':['8VC ANSE SPV, LP','Anduril Industries, Inc.'],
 'ramp':['Ramp Business Corp.'],'flock':['Flock Group, Inc.'],
 'shield':['Shield AI Holdings, Inc.'],
 'oai':['AI-LLM, LLC','OpenAI Group PBC']
}
def require(ok,why):
    if not ok:
        raise ValueError(why)

def statement(body,period):
    text=' '.join(html.unescape(re.sub('<[^>]*>',' ',body)).replace('\u200c','').replace('\u200b','').split())
    require(re.search(r'Fundrise Innovation Fund,? LLC',text,re.I) and 'in thousands' in text.lower(),'unrecognized statement')
    date=dt.date.fromisoformat(period)
    stamp=f'{date:%B} {date.day}, {date.year}'
    pattern=(r'Net Asset Value Net Assets \$ ([\d ,]+) Common shares outstanding as of '+stamp+
             r'; unlimited shares authorized ([\d ,]+) Net Asset Value Per Share \$ ([\d ]+\.\s?\d\d)\b')
    rows=set(re.findall(pattern,text,re.I))
    require(len(rows)==1,'missing or ambiguous dated balance sheet')
    assets,shares,nav=[D(re.sub('[, ]','',x)) for x in rows.pop()]
    require(shares>0 and assets>0 and nav>0,'invalid balance sheet')
    totals=set(re.findall(r'Total investments, at value \(Cost \$[\d ,]+\) \$ ([\d ,]+?,\s?\d\s?\d\s?\d)\s+\d[\d .]*\s?%',text,re.I))
    require(len(totals)==1,'missing or ambiguous investment total')
    gross=D(re.sub('[, ]','',totals.pop()))*1000
    weights=set(re.findall(r'OpenAI Group PBC(?: \(\d+\))* (?:LLC Interest|Common Stock) (\d{1,2}\.\d+)\s?%',text,re.I))
    require(len(weights)<=1,'conflicting OpenAI weights')
    return assets*1000,int(shares),nav,gross,D(weights.pop()) if weights else None

def reconcile(xml,body,period):
    root=ET.fromstring(xml)
    require(root.tag=='{http://www.sec.gov/edgar/nport}edgarSubmission','wrong N-PORT format')
    for el in root.iter():
        el.tag=el.tag.split('}')[-1]
    require(root.findtext('headerData/submissionType') in ('NPORT-P','NPORT-P/A'),'wrong form')
    gen=root.find('formData/genInfo')
    require(gen.findtext('regCik')=='0001867090' and gen.findtext('regFileNumber')=='811-23708'
            and gen.findtext('repPdDate')==period,'different issuer or reporting period')
    fund=root.find('formData/fundInfo')
    net=D(fund.findtext('netAssets'))
    require(D(fund.findtext('totAssets'))-D(fund.findtext('totLiabs'))==net,'assets less liabilities mismatch')
    rounded,count,nav,gross,weight=statement(body,period)
    require(abs(net-rounded)<=500 and abs(net/count-nav)<=D('.005'),'net assets, shares or NAV mismatch')
    rows=root.findall('formData/invstOrSecs/invstOrSec')
    require(rows,'empty portfolio')
    positive=D(0)
    amounts={k:D(0) for k in NAMES}
    seen=set()
    for row in rows:
        name=row.findtext('name').strip()
        value=D(row.findtext('valUSD'))
        require(value.is_finite(),'nonfinite value')
        positive+=max(value,D(0))
        for key,names in NAMES.items():
            if name not in names:
                continue
            identity=(name,row.findtext('title'),row.findtext('cusip'))
            require(identity not in seen and value>=0 and row.findtext('curCd')=='USD','duplicate or unsupported modeled lot')
            seen.add(identity)
            amounts[key]+=value
    require(abs(positive-gross)<=500,'holdings do not tie to total investments')
    # AI-LLM is mixed. Never sum a look-through exposure and its parent.
    if amounts['oai']:
        if weight is None:
            amounts['oai']=D(0)
        else:
            estimate=(net*weight/100).quantize(D('1E3'))
            require(estimate<=amounts['oai']+net*D('.0005'),'issuer weight exceeds vehicle value')
            amounts['oai']=min(estimate,amounts['oai'])
    require(sum(amounts.values())<=positive,'modeled portfolio exceeds investments')
    return dict(date=period,net=float(net),shares=count,nav=float(nav),investments=float(positive),
                lines=len(rows),holdings={k:float(v) for k,v in amounts.items()})

def events(state):
    # Keep dated assumptions even if several rounds arrive before the next report.
    history=state.setdefault('valuationHistory',{'oai':{'2026-11-06':1250}})
    for key,value in state['marks'].items():
        item=state['financings'][key]
        require(key in PRIVATE and not item.get('announced') and item['value']==value,'unverified mark')
        history.setdefault(key,{})[item['date']]=value
    return history

def latest(history,key,cutoff,fallback):
    dated=history.get(key,{})
    return dated.get(max((d for d in dated if d<=cutoff),default=''),fallback)

def references(state,record,price):
    cutoff=record['date']
    refs=INITIAL.copy()
    history=events(state)
    for key in PRIVATE:
        refs[key]=latest(history,key,cutoff,refs[key])
    if cutoff>START:
        for key,symbol in [('ant','ANT'),('spcx','SPCX')]:
            if record['holdings'][key]:
                refs[key]=price(symbol,cutoff)
                require(0<refs[key]<=1000,'invalid reference close')
    return refs

def delta_defaults(state,base):
    # No prior projected change ever carries into net assets.
    out=base['refs'].copy()
    for key in PRIVATE:
        rounds=state['valuationHistory'].get(key,{})
        new=[d for d in rounds if base['date']<d<=state['session']]
        if new:
            out[key]=rounds[max(new)]
    if state['session']>base['date']:
        out.update(ant=state['prices']['ANT'],spcx=state['prices']['SPCX'])
    return out

def activate(state,record,price):
    require(record['date']<=state['session'],'market close predates new baseline')
    book=state.setdefault('baselines',{})
    prior=book.get(state.get('active'),{})
    require(record['date']>=prior.get('date',START),'baseline regression')
    if prior and prior['date']==record['date'] and not prior.get('interim'):
        for key in ('port','report'):
            if record[key+'Acc']!=prior[key+'Acc']:
                require((record.get(key+'Filed',''),record[key+'Acc']) >=
                        (prior.get(key+'Filed',''),prior[key+'Acc']),'older filing revision')
    if prior and all(prior.get(k)==v for k,v in record.items() if not k.endswith('Filed')):
        return
    refs=references(state,record,price)
    value={**record,'refs':refs}
    fingerprint=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()[:12]
    version=record['date'].replace('-','')+'-'+fingerprint
    if not book and record['date']==START:
        require(record['shares']==36247380 and record['net']==809498666.89 and
                record['holdings']==dict(ant=173628474,spcx=22330250,oai=71236000,db=127598526,
                                         ramp=36987960,anduril=26824377,flock=24179907,shield=5100135.13),
                'legacy link basis differs from original release')
        version=FIRST
    book[version]=value
    state['active']=version

def roll(state,root,price,log,warn):
    events(state)
    path=root/'portfolio.json'
    if not path.exists():
        warn('No portfolio filing manifest. Holding previous basis.')
        return
    files=json.loads(path.read_text())
    active=state.get('baselines',{}).get(state.get('active'),{})
    floor=active.get('date',START)
    periods=sorted({f['period'] for f in files if f['period']>=floor},reverse=True)
    state.pop('pendingPortfolio',None)
    for period in periods:
        group=[f for f in files if f['period']==period]
        pair={f['kind']:f for f in sorted(group,key=lambda x:(x['filed'],x['acc']))}
        if not {'port','report'}<=pair.keys():
            if period>floor:
                state.setdefault('pendingPortfolio',period)
            log(f'- {period} pending a matched holdings and share disclosure. Prior basis retained.')
            continue
        port,report=pair['port'],pair['report']
        try:
            data=reconcile(port['body'],report['body'],period)
            for o in [state['official'],state['coverage'].get('fundReport'),state['coverage'].get('secNav')]:
                if o and o['date']==period:
                    require(o['nav']==data['nav'],'conflicting official NAV')
            data.update(portFiled=port['filed'],reportFiled=report['filed'],portAcc=port['acc'],reportAcc=report['acc'],portUrl=port['url'],reportUrl=report['url'])
            activate(state,data,price)
            log(f"- Matched {period} · {data['lines']} positions · {data['shares']:,} shares · NAV ${data['nav']:.2f}")
        except Exception as exc:
            state.setdefault('pendingPortfolio',period)
            warn(f'Failed to reconcile {period} ({type(exc).__name__}: {str(exc)[:120]}). Previous portfolio retained.')
        break
