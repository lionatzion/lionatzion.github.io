"""Run on GitHub Ubuntu. Public data only. Dates and sessions use New York time."""
import collections, datetime as dt, html, json, os, re
import shutil, subprocess, sys, time, urllib.parse, urllib.request
import urllib.error
import email.utils
import reports, financing, baseline, capital
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
DAY = dt.timedelta(days=1)
ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "vcx/app.js"
PAT = re.compile(r'(?<=const snapshot = )\{.*?\}(?=;\n// END VCX SNAPSHOT)', re.S)
SYMBOLS = {"VCX":"nyse", "ANT":"nasdaq", "SPCX":"nasdaq"}
FUND = reports.FUND
SEC_DATA = Path(os.environ.get('RUNNER_TEMP','/tmp'))/'vcx-sec'
CIK = '0001867090'
SUMMARY = []
ISSUES = []

def check(value, message):
    if not value:
        raise ValueError(message)

def log(message):
    print(message, flush=True)
    SUMMARY.append(message)

def warn(message):
    ISSUES.append(message)
    print('::warning::' + message)
    SUMMARY.append('**Attention** ' + message)

# Bound extra waiting across all sources in this single-process refresh.
RETRY_BUDGET = 90


def get(url):
    global RETRY_BUDGET
    request = urllib.request.Request(url, headers={
        'User-Agent':'VCX Research Monitor/1.0 (https://github.com/lionatzion/lionatzion.github.io/issues)',
        'Accept':'*/*'})
    for delay in (2, 6, None):
        try:
            with urllib.request.urlopen(request,timeout=18) as response:
                return response.read(12_000_000).decode('utf-8','replace')
        except urllib.error.HTTPError as exc:
            exc.close()
            if delay is None or exc.code not in (429, 500, 502, 503, 504):
                raise
            retry = (exc.headers or {}).get('Retry-After')
            if retry:
                if retry.isdecimal():
                    seconds = int(retry)
                else:
                    until = email.utils.parsedate_to_datetime(retry)
                    seconds = (until - dt.datetime.now(dt.timezone.utc)).total_seconds()
                if seconds > 30:
                    raise
                delay = max(delay, seconds)
        except urllib.error.URLError as exc:
            if delay is None or not isinstance(exc.reason, (TimeoutError, ConnectionError)):
                raise
        except (TimeoutError, ConnectionError):
            if delay is None:
                raise
        # Reserve the timeout of the extra request as well as its backoff.
        if RETRY_BUDGET < delay + 18:
            raise TimeoutError("Source retry budget exhausted")
        RETRY_BUDGET -= delay + 18
        time.sleep(delay)

def attempt(label, fn):
    try:
        return fn()
    except Exception as e:
        log(f'- {label} unavailable ({type(e).__name__}, {getattr(e,"code","unreadable response")})')
        return None

def easter(year):
    a=year%19
    b,c=divmod(year,100)
    d,e=divmod(b,4)
    h=(19*a+b-d-(b-(b+8)//25+1)//3+15)%30
    i,k=divmod(c,4)
    l=(32+2*e+2*i-h-k)%7
    m=(a+11*h+22*l)//451
    month,day=divmod(h+l-7*m+114,31)
    return dt.date(year,month,day+1)

def trading(d):
    if d.weekday()>=5:
        return False
    def observed(month,day):
        x=dt.date(d.year,month,day)
        return x+DAY*{5:-1,6:1}.get(x.weekday(),0)
    holidays={easter(d.year)-2*DAY,observed(6,19),observed(7,4),observed(12,25)}
    if d.month==1 and (d.day==1 or (d.day==2 and d.weekday()==0)):
        return False
    if d.weekday()==0 and ((d.month in (1,2) and 15<=d.day<=21) or
                          (d.month==5 and d.day>=25) or (d.month==9 and d.day<=7)):
        return False
    return d not in holidays and not (d.month==11 and d.weekday()==3 and 22<=d.day<=28)

def target(now, manual):
    # Even short sessions get the same late check, well after the closing auction.
    # A delayed run or next-morning recovery belongs to the previous session.
    d=now.date() if now.hour>=17 else now.date()-DAY
    if not manual:
        return d if trading(d) else None
    while not trading(d):
        d-=DAY
    return d

def plain(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',s)).split())

def history(body,symbol,date):
    title=re.search(r'<title[^>]*>(.*?)</title>',body,re.I|re.S)
    check(title and re.search(r'\b'+symbol+r'\b',plain(title[1])),'symbol mismatch')
    dates={str(date),date.strftime('%b ')+str(date.day)+date.strftime(', %Y')}
    header=False
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',body,re.I|re.S):
        cells=[plain(x) for x in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',row,re.S|re.I)]
        if len(cells)<7:
            continue
        if cells[0].startswith('Date'):
            header=cells[1:5]==['Open','High','Low','Close']
            continue
        if header and cells[0] in dates:
            _,high,low,close=[float(x.replace(',','').replace('$','')) for x in cells[1:5]]
            check(0<low<=close<=high and .01<=close<=1000,'bad OHLC')
            check(any(re.fullmatch(r'[1-9][\d,]*',x) for x in cells[6:]),'missing volume')
            return round(close,2)
    raise ValueError('missing dated history')

def yahoo(symbol,date,previous,span='1mo'):
    data=json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range={span}&events=splits'))['chart']['result'][0]
    check(data['meta']['symbol']==symbol and data['meta']['currency']=='USD','bad ticker')
    for split in data.get('events',{}).get('splits',{}).values():
        if previous<dt.datetime.fromtimestamp(split['date'],NY).date()<=date:
            return 'split'
    bars=data['indicators']['quote'][0]
    for i,t in enumerate(data['timestamp']):
        if dt.datetime.fromtimestamp(t,NY).date()==date:
            close=bars['close'][i]
            if close is None:
                # The daily bar can lag the regular session's final print.
                # A dated close still requires a match at a separate provider.
                meta=data['meta']
                stamp=dt.datetime.fromtimestamp(meta['regularMarketTime'],NY)
                cutoff=meta.get('currentTradingPeriod',{}).get('regular',{}).get('end')
                end=dt.datetime.fromtimestamp(cutoff,NY) if cutoff else dt.datetime.combine(date,dt.time(16),NY)
                check(end.date()==date and end.hour in (13,16) and end.minute==0 and
                      0<=(stamp-end).total_seconds()<=180,'not a dated regular closing print')
                close=meta['regularMarketPrice']
            check(.01<=close<=1000 and bars['low'][i]<=close<=bars['high'][i] and bars['volume'][i]>0,'bad bar')
            return round(close,2)
    raise ValueError('missing session')

def consensus(values):
    check('split' not in values,'split detected')
    count=collections.Counter(v for v in values if isinstance(v,(int,float)))
    check(count and count.most_common(1)[0][1]>=2,'no consensus')
    return count.most_common(1)[0][0]

def quotes(date,old):
    previous=dt.date.fromisoformat(old['session'])
    check(date>=previous,'date regression')
    result={}
    for sym,exchange in SYMBOLS.items():
        slug=sym.lower()
        sources={'Stock Analysis':f'https://stockanalysis.com/stocks/{slug}/history/',
                 'ChartExchange':f'https://chartexchange.com/symbol/{exchange}-{slug}/historical/'}
        vals={k:attempt(sym+' '+k,lambda:history(get(url),sym,date)) for k,url in sources.items()}
        vals['Yahoo Finance']=attempt(sym+' Yahoo Finance',lambda:yahoo(sym,date,previous))
        log(f'- {sym} on {date} · '+', '.join(f'{k} {v}' for k,v in vals.items()))
        result[sym]=consensus(vals.values())
        check(.55<result[sym]/old['prices'][sym]<1.65,'large move, review corporate actions')
    return result

def filings(today,old):
    data=json.loads((SEC_DATA/'submissions.json').read_text())
    check(int(data['cik'])==int(CIK),'wrong CIK')
    rows=data['filings']['recent']
    check(rows['filingDate'],'empty SEC index')
    for date,form,accession in zip(rows['filingDate'], rows['form'],rows['accessionNumber']):
        if old<=date<=str(today) and re.fullmatch(r'\d{10}-\d{2}-\d{6}',accession):
            link=f'https://www.sec.gov/Archives/edgar/data/1867090/{accession.replace("-","")}/{accession}-index.html'
            log(f'- [{date} {form}]({link}) · review any share or holdings changes')
    return True

def mirror(today,old):
    url='https://stockmarketwatch.com/stock/VCX/filings'
    body=get(url)
    check('/edgar/data/1867090/' in body,'wrong issuer')
    rows=re.findall(r'(20\d\d-\d\d-\d\d) ([A-Za-z0-9/-]+) (\d{10}-\d{2}-\d{6}) SEC',plain(body))
    check(rows,'no filings')
    log(f'- [VCX filing index]({url}) · latest filing {rows[0][0]}')
    for date,form,acc in rows:
        if old<=date<=str(today):
            log(f'- [{date} {form}](https://www.sec.gov/Archives/edgar/data/1867090/{acc}.txt) · check for changed NAV or holdings')
    return True

def nav_fact(data,today):
    check(int(data['cik'])==int(CIK),'wrong issuer')
    facts=data['facts']['us-gaap']['NetAssetValuePerShare']['units']['USD/shares']
    eligible=[f for f in facts if f['form'].split('/')[0] in ('N-CSR','N-CSRS')
              and f['end']<=f['filed']<=str(today) and re.fullmatch(r'\d{10}-\d{2}-\d{6}',f['accn'])]
    if not eligible:
        log('Aggregate SEC feed has no shareholder-report NAV. Checking the original filings.')
        return None
    f=max(eligible,key=lambda x:(x['end'],x['filed']))
    check(len({x['val'] for x in eligible if (x['end'],x['filed'])==(f['end'],f['filed'])})==1,'ambiguous NAV')
    check(0<f['val']<1000,'invalid NAV')
    acc=f['accn']
    return {'date':f['end'],'nav':f['val'],'url':f'https://www.sec.gov/Archives/edgar/data/1867090/{acc.replace("-","")}/{acc}-index.html'}

def fund_page():
    body=attempt("Fundrise HTML",lambda:get(FUND)) or ""
    if len(body)<25000 and shutil.which('google-chrome'):
        body=subprocess.run(['google-chrome','--headless','--disable-gpu','--virtual-time-budget=12000',
                             '--dump-dom',FUND],capture_output=True,timeout=45,check=True).stdout.decode(errors='replace')
    content=plain(re.sub(r'<(script|style)\b.*?</\1>',' ',body,flags=re.I|re.S))
    check('VCX' in content and re.search('net asset value|\\bNAV\\b',content,re.I),'fund page unavailable')
    return content

def fund_nav(content,today):
    return reports.notice('VCX '+content,today)

def rss(query,since):
    params=urllib.parse.urlencode({'q':query+' after:'+since,'hl':'en-US','gl':'US','ceid':'US:en'})
    url='https://news.google.com/rss/search?'+params
    doc=ET.fromstring(get(url))
    check(doc.find('channel/title') is not None,'unavailable news feed')
    items=[]
    for item in doc.findall('./channel/item'):
        title=item.findtext('title','')
        link=item.findtext('link','')
        if not re.fullmatch(r'https://news\.google\.com/[A-Za-z0-9_/?&=.-]+',link):
            continue
        if re.search(r'valuation|funding|valued at|raises? |IPO|net asset value|\bNAV\b|secondary sale|stock split|financing|tender offer',title,re.I):
            safe=re.sub(r'[^\w ,.$%:/+-]',' ',title)[:155]
            items.append(f'- [{safe}]({link})')
    return list(dict.fromkeys(items))

def review(state,today):
    since=(dt.date.fromisoformat(state['fundReview'] or '2026-12-11')-DAY).isoformat()
    log('### Fundrise and EDGAR')
    index=attempt('EDGAR submissions',lambda:filings(today,since))
    direct=index
    if not index:
        index=attempt('Filing index',lambda:mirror(today,since))
    fact=attempt('SEC XBRL',lambda:nav_fact(json.loads((SEC_DATA/'facts.json').read_text()),today))
    if fact:
        log(f"- [SEC structured NAV]({fact['url']}) · {fact['date']} · ${fact['nav']:.2f}")
    documents=[]
    tagged=[]
    if (SEC_DATA/'notices.json').exists():
        for item in json.loads((SEC_DATA/'notices.json').read_text()):
            if item['form'].split('/')[0] in ('N-CSR','N-CSRS') and item['period'] and item['period']<=item['date']:
                tag=attempt('Inline XBRL',lambda:reports.inline_nav(item['body'],item['period'],item['url']))
                if tag:
                    tagged.append(tag)
                    log(f"- [SEC inline XBRL]({tag['url']}) · {tag['date']} NAV ${tag['nav']:.2f}")
            content=plain(re.sub(r'<(script|style|ix:header)\b.*?</\1>',' ',item['body'],flags=re.S|re.I))
            try:
                observation=reports.notice(content,dt.date.fromisoformat(item['date']),item['url'])
            except ValueError:
                warn('Ambiguous SEC disclosure. Check '+item['url'])
                continue
            if (not observation and item['form'].split('/')[0]=='424B3' and
                    re.search(r"(?:net asset value|NAV) as of [A-Z][a-z]+ [0-9]{1,2}, 20[0-9]{2}.{0,60}\$",content,re.I)):
                warn('Unparsed dated NAV in prospectus supplement. Review '+item['url'])
            if observation:
                documents.append(observation)
                log(f"- [SEC report]({item['url']}) · {observation['date']} NAV ${observation['nav']:.2f}")
    if fact:
        tagged.append(fact)
    fact=max(tagged,key=lambda x:x['date'],default=None)
    pdf=attempt('Fundrise reports',lambda:reports.reports(today,attempt,log))
    page=attempt('Fundrise investor page',fund_page)
    reported=attempt('Fundrise NAV',lambda:fund_nav(page,today)) if page else None
    leads=attempt('Fund disclosure news',lambda:rss('("Fundrise Innovation Fund" OR "Fundrise VCX") (NAV OR "net asset value" OR holdings)',since))
    for row in (leads or [])[:10]:
        log(row)
    state['coverage']={
        'secIndex': bool(direct), 'secondaryIndex': bool(index and not direct),
        'fundReport':pdf, 'secNav':fact, 'secNotice':bool(documents),
        'secFacts': bool(fact), 'fundPage': bool(page), 'fundNews': leads is not None,
        'attempt': str(today)
    }
    if (index or fact or documents) and (pdf or page or leads is not None):
        state['fundReview']=str(today)
    else:
        warn('Incomplete fund scan. Retained prior scan date.')
    if not direct or not (pdf or page):
        print('::warning::Partial coverage of Fundrise or EDGAR. See run summary.')
    if not (fact or pdf or reported or documents):
        warn('No dated NAV source was accessible. Retained last verified figure.')
    options=[x for x in (pdf,reported,*tagged,*documents) if x and x['date']>=state['official']['date']]
    for option in options:
        if len({x['nav'] for x in options if x['date']==option['date']})>1:
            warn('Official sources conflict on '+option['date'])
            break
    if options:
        latest=max(options,key=lambda x:x['date'])
        if any(x['date']==latest['date'] and x['nav']!=latest['nav'] for x in options+[state['official']]):
            warn('Conflicting reported NAV. Previous NAV retained.')
        elif latest['date']>state['official']['date']:
            state['official']=latest
            log(f"New reported NAV {latest['date']} at ${latest['nav']}. Holdings remain separate.")
    log('### Dated company financing disclosures')
    financing.update(state,today,get,attempt,log,warn)
    log('### Valuation leads for review')
    start=(dt.date.fromisoformat(state['companyReview'] or '2026-12-11')-DAY).isoformat()
    # Issuer indexes are the primary data. Batch supplementary news queries.
    groups=['("OpenAI" OR "Databricks" OR "Ramp fintech" OR "Anduril")',
            '("Flock Safety" OR "Shield AI" OR "Anthropic" OR "SpaceX")']
    complete=True
    for group in groups:
        time.sleep(2)
        results=attempt('Portfolio news',lambda:rss(group+' (valuation OR funding OR "stock split" OR financing OR IPO OR "tender offer")',start))
        if results is None:
            complete=False
            break
        log(f'**{group}** · {len(results)} leads')
        for item in results[:16]:
            log(item)
    state['coverage']['companyNews']=complete
    state['coverage']['issuerScanComplete']=len(state['coverage'].get('issuerIndexes',[]))==len(financing.SOURCES)
    if complete:
        state['companyReview']=str(today)
    elif state['coverage']['issuerScanComplete']:
        print('::warning::Supplemental news unavailable. Issuer indexes scanned, news date retained.')
    else:
        warn('Incomplete issuer and news scans. Retained prior scan date.')

def period_close(symbol,period):
    day=dt.date.fromisoformat(period)
    while not trading(day):
        day-=DAY
    slug=symbol.lower()
    links=[f'https://stockanalysis.com/stocks/{slug}/history/',
           f'https://chartexchange.com/symbol/{SYMBOLS[symbol]}-{slug}/historical/']
    values=[attempt(symbol+' reference',lambda:history(get(url),symbol,day)) for url in links]
    values.append(attempt(symbol+' history',lambda:yahoo(symbol,day,day,'1y')))
    value=consensus(values)
    log(f'- {symbol} reference close {day} · ${value:.2f}')
    return value

def run():
    now=dt.datetime.now(NY)
    planned=os.getenv('VCX_SESSION')
    date=dt.date.fromisoformat(planned) if planned else target(now,os.getenv('GITHUB_EVENT_NAME')!='schedule')
    if planned:
        check(trading(date) and date==target(now,True),'Invalid or expired session plan')
    if not date:
        log('Exchange holiday. Skipping refresh.')
        return
    code=APP.read_text()
    state=json.loads(PAT.search(code)[0])
    log(f'## VCX · completed session {date}')
    prices=attempt('Complete closing price set',lambda:quotes(date,state))
    if prices:
        state.update(session=str(date),prices=prices)
    else:
        warn('Price verification failed. All previous prices and their date retained.')
    review(state,now.date())
    log('### Portfolio reconciliation')
    baseline.roll(state,SEC_DATA,period_close,log,warn)
    log('### Share issuance and repurchases')
    notices=SEC_DATA/'notices.json'
    gaps=SEC_DATA/'capital-gaps.json'
    capital.update(state,json.loads(notices.read_text()) if notices.exists() else [],plain,log,warn,
                   json.loads(gaps.read_text()) if notices.exists() and gaps.exists() else ['Missing SEC capital scan'])
    current=state['baselines'][state['active']]
    state['defaults']=baseline.delta_defaults(state,current)
    label='Estimated' if current.get('interim') else 'Reconciled'
    log(f"{label} holdings {current['date']} · {current['shares']:,} shares · net assets ${current['net']:,.2f}")
    if not ISSUES and state['session']==str(date):
        state['completed']=str(date)
    else:
        state.pop('completed',None)
    candidate=PAT.sub(lambda _:json.dumps(state,indent=2,allow_nan=False),code,count=1)
    if '--apply' in sys.argv and json.loads(PAT.search(code)[0])!=state:
        APP.write_text(candidate)
    log(f"Snapshot · {state['session']} · {state['prices']}")
    if ISSUES and os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            print('incomplete=true',file=f)

if __name__=='__main__':
    try:
        run()
    finally:
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
                print('\n\n'.join(SUMMARY),file=f)
