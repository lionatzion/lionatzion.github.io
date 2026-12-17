"""Dated, completed VCX common-share transactions. Amounts are integer cents."""
import calendar
import datetime as dt
import hashlib
import json
import re
from decimal import Decimal as D, ROUND_HALF_UP

START='2026-10-01'  # September financial statements already include earlier activity.
SEC='https://www.sec.gov/Archives/edgar/data/1867090/'
DATE=r'[A-Za-z]+ \d{1,2}, 20\d\d'
NUMBER=r'(?:\d{1,3}(?:,\d{3})+|\d+)'
PERIOD=re.compile(
    rf'(?:from |between )({DATE}) (?:through|to|and) ({DATE})|on ({DATE})|'
    rf'(?:during|for|in) (?:the )?(?:(month|three months|quarter|six months|year) ended ({DATE})|(?:month of )?([A-Za-z]+ 20\d\d))',re.I)
TRADE=re.compile(
    rf"\b(?:the Fund|Fundrise Innovation Fund,? LLC|we) (?:has |have )?"
    rf"(sold|issued(?: and sold)?|repurchased|bought back|purchased) (?:a total of |an aggregate of )?"
    rf"({NUMBER}) (?:of (?:its|our) (?:own )?)?(?:Common Shares|shares of (?:its |our |the Fund[’']s )?common stock|shares\b(?= (?:under|pursuant to) (?:its |the |our )?(?:share |stock )?repurchase program))\b",re.I)
PRICE=re.compile(r'(?:(?:weighted[- ])?average (?:repurchase |sale |purchase )?price(?: per share)? of \$\s*([\d,]+(?:\.\d+)?)|(?:at|for) \$\s*([\d,]+(?:\.\d+)?)(?= per (?:common )?share| each))',re.I)
MONEY=re.compile(r'(net proceeds|gross proceeds|proceeds(?: as a result of these sales of (?:common shares|shares of common stock))?|(?:aggregate |total )?(?:purchase price|repurchase price|cost|consideration|amount paid)|for (?:a total of |an aggregate of )?)'
                 r'\s*(?:of |were |was |totaled |amounted to |approximately )*\$\s*([\d,]+(?:\.\d+)?)(?: (million|billion|thousand)\b| \(amount in (thousands)\))?',re.I)
PROHIBITED=re.compile(r'\b(?:hypothetical|illustrative|example|assuming|if|pro forma|anticipated|could|would|expected|proposed|intends?|up to|subject to)\b',re.I)


def date(s):
    return dt.datetime.strptime(s,'%B %d, %Y').date()


def interval(m):
    a,b,single,months,end,month=m.groups()
    if a:
        return date(a),date(b)
    if single:
        return date(single),date(single)
    if month:
        start=dt.datetime.strptime(month,'%B %Y').date()
        return start,start.replace(day=calendar.monthrange(start.year,start.month)[1])
    finish=date(end)
    count={'month':1,'quarter':3,'three months':3,'six months':6,'year':12}[months.lower()]
    if finish.day!=calendar.monthrange(finish.year,finish.month)[1]:
        raise ValueError('unclear reporting period')
    y,m=divmod(finish.year*12+finish.month-count,12)
    return dt.date(y,m+1,1),finish


def cents(value):
    return int((D(value)*100).quantize(D('1'),rounding=ROUND_HALF_UP))


def cash(text,count,kind):
    """Prefer after-cost amounts. Gross or average-price amounts remain estimates."""
    prices={D(x.replace(',','')) for pair in PRICE.findall(text) for x in pair if x}
    amounts={}
    for match in MONEY.finditer(text):
        label,value,scale,units=match.groups()
        if text[:match.start()].lower().endswith('average ') or re.match(r' (?:per (?:common )?share|each)',text[match.end():],re.I):
            continue
        label=label.lower()
        if kind=='issued' and 'proceeds' not in label and not label.startswith('for '):
            continue
        if kind=='repurchased' and 'proceeds' in label:
            continue
        mult={'':1,'million':10**6,'billion':10**9,'thousand':1000,'thousands':1000}[(scale or units or '').lower()]
        value=D(value.replace(',',''))
        level='net' if label=='net proceeds' else 'cost' if kind=='repurchased' else 'gross'
        if mult!=1: level+=' rounded'
        amounts.setdefault(level,set()).add(cents(value*mult))
    if len(prices)>1 or any(len(v)!=1 for v in amounts.values()):
        return None,'conflicting cash amounts'
    price=next(iter(prices),None)
    for level in ('net','net rounded','cost','cost rounded','gross','gross rounded'):
        if level in amounts:
            total=next(iter(amounts[level]))
            if price and abs(total-cents(price*count))>max(100,count,round(total*.05)):
                return None,'price and amount disagree'
            return total,level
    if price:
        return cents(price*count),'average price'
    return None,'missing cash amount'


def parse(item,body):
    """Only accept filings selected by the CIK-restricted collector. Never scan news."""
    if not re.fullmatch(re.escape(SEC)+r'\d{18}/[\w.-]+\.html?',item['url']):
        raise ValueError('unrecognized SEC document')
    if not re.search(r'Fundrise Innovation Fund,? LLC',body,re.I):
        return [],[]
    body=' '.join(re.sub(r'[\u200b-\u200d\ufeff]','',body).split())
    # Normalize only explicit passive sentences that attribute the trade to VCX.
    body=re.sub(rf"\b({NUMBER}) (?:of (?:its|our) )?Common Shares (?:were|have been) (sold|issued|repurchased) by (?:the Fund|us)\b",
                r'the Fund \2 \1 Common Shares',body,flags=re.I)
    body=re.sub(rf"\b(the Fund|we) (repurchased|bought back|issued) ({NUMBER}) (?:of (?:its|our) )?shares(?= (?:at |for |under |pursuant to |on |during |from |between )|[.,;])",
                r'\1 \2 \3 Common Shares',body,flags=re.I)
    records=[]
    issues=[]
    for m in TRADE.finditer(body):
        left=re.split(r'(?<=[.!?;])\s+',body[max(0,m.start()-200):m.start()])[-1]
        tail=re.split(r'(?<=[.!?;])\s+',body[m.end():m.end()+450],maxsplit=2)
        right=tail[0]
        # Fundrise often places aggregate proceeds in the following sentence.
        if len(tail)>1 and re.match(r'(?:the )?(?:(?:net |gross )?proceeds|(?:total |aggregate )?(?:cost|purchase price))\b',tail[1],re.I):
            right+=' '+tail[1]
        if PROHIBITED.search(left+' '+right):
            continue
        if re.search(r'\b(?:reinvestment|conversion|exchange for|stock dividend|noncash|non-cash)\b',right,re.I):
            issues.append('Noncash share change needs reconciliation')
            continue
        if re.match(r'\s+(?:of |in )(?!the Fund\b|its own\b|our own\b|the open market\b|open.market transactions|connection with|[A-Z][a-z]+ 20\d\d)',right,re.I):
            continue
        action=m[1].lower()
        if action=='purchased' and not re.search(r'repurchase program|of its (?:own )?common shares',m[0]+right,re.I):
            continue
        kind='issued' if action in ('sold','issued','issued and sold') else 'repurchased'
        count=int(m[2].replace(',',''))
        if not count: continue
        windows=[x for x in PERIOD.finditer(left) if re.fullmatch(r'[, ]*',left[x.end():])]
        if not windows:
            windows=list(PERIOD.finditer(right))
        try:
            if len(windows)!=1: raise ValueError('missing transaction period')
            start,end=interval(windows[0])
            if start>end or str(end)>item['date']: raise ValueError('invalid transaction period')
        except ValueError:
            issues.append('Unclear transaction dates')
            continue
        if str(end)<START: continue
        if re.search(r'\b(?:sold|repurchased|issued|bought back|purchased) (?:a total of )?[0-9]',right,re.I):
            issues.append('Multiple transactions in a single statement')
            continue
        amount,source=cash(right,count,kind)
        if amount is not None and not (count<=amount<=100000*count):
            amount,source=None,'invalid cash amount'
        records.append(dict(kind=kind,start=str(start),end=str(end),count=count,cents=amount,
            method=source,filed=item['date'],url=item['url'],amended=item['form'].endswith('/A')))
    # Surface probable execution language outside the supported statement forms.
    for match in re.finditer(rf'\b(?:the Fund|we) (?:has |have )?(?:repurchased|bought back|issued|sold) (?:approximately |a total of |an aggregate of )?{NUMBER} (?:of (?:its|our) )?(?:common )?shares\b',body,re.I):
        if not TRADE.match(body,match.start()) and not re.match(r' (?:of|in) (?!its|our|the Fund)',body[match.end():],re.I):
            issues.append('Unrecognized share transaction format')
    return records,issues


def choose(records):
    """Consolidate repeat reports of one inclusive period without summing them."""
    fixes=[r for r in records if r['amended']]
    if fixes:
        latest=max(r['filed'] for r in fixes)
        records=[r for r in fixes if r['filed']==latest]
    priority={'net':0,'cost':0,'net rounded':1,'cost rounded':1,'gross':2,'gross rounded':3,'average price':4}
    chosen=min(records,key=lambda r:(priority.get(r['method'],9),r['filed'],r['url']))
    for r in records:
        if r['count']!=chosen['count'] or (r['method']==chosen['method'] and r['cents']!=chosen['cents']):
            raise ValueError('conflicting same-period totals')
        if r['cents'] and chosen['cents'] and abs(r['cents']-chosen['cents'])>max(100,chosen['cents']*.05):
            raise ValueError('conflicting proceeds')
    return chosen


def reconcile(history,base,session,program):
    """Rebuild from the immutable holdings date, never from yesterday's adjusted count."""
    grouped={}
    for r in history:
        grouped.setdefault((r['kind'],r['start'],r['end']),[]).append(r)
    rows=[]
    pending=[]
    for key,records in sorted(grouped.items()):
        try:
            r=choose(records)
        except ValueError as exc:
            if key[2]>base['date'] or base.get('interim') or key[0]=='repurchased': pending.append(str(exc))
            continue
        if base.get('interim') and r['end']<=base['date'] and (
                r['kind']=='repurchased' or r['count']>base['issued'] or
                (r['start']==START and r['end']==base['date'] and r['count']!=base['issued'])):
            pending.append('transaction inconsistent with interim share estimate')
        rows.append(dict(r,status='included' if r['end']<=base['date'] else 'deferred'))
    applied=[]
    for kind in ['issued','repurchased']:
        # Disjoint periods add. A containing cumulative total replaces its parts.
        buckets=[]
        for r in sorted((x for x in rows if x['kind']==kind and x['end']<=session),
                        key=lambda x:(x['start'], -date_number(x['end']))):
            if buckets and r['start']<=buckets[-1]['end']:
                parent=buckets[-1]
                if r['end']>parent['end'] or r['count']>parent['count']:
                    if r['end']>base['date']:pending.append('overlapping or inconsistent periods')
                    r['status']='review'
                else:
                    r['status']='covered'
                continue
            buckets.append(r)
        for r in buckets:
            if r['end']<=base['date']: continue
            # Reject a cumulative report smaller than its disjoint component periods.
            parts=[]
            for child in sorted((x for x in rows if x['kind']==kind and x is not r and
                                 r['start']<=x['start']<=x['end']<=r['end']),
                                key=lambda x:(x['start'],-date_number(x['end']))):
                if not parts or child['start']>parts[-1]['end']:
                    parts.append(child)
            covered=sum(x['count'] for x in parts)
            days=sum(date_number(x['end'])-date_number(x['start'])+1 for x in parts)
            entire=days==date_number(r['end'])-date_number(r['start'])+1
            if covered>r['count'] or (entire and covered!=r['count']):
                pending.append('inconsistent cumulative share count')
            if r['method'] in ('cost','net','gross') and all(x['method']==r['method'] for x in parts):
                subtotal=sum(x['cents'] for x in parts)
                if subtotal>r['cents'] or (entire and subtotal!=r['cents']):
                    pending.append('inconsistent cumulative cash total')
            amount,count=r['cents'],r['count']
            if r['start']<=base['date']:
                # Only remove an exact, like-for-like prefix. No daily proration.
                prefix=next((x for x in rows if x['kind']==kind and x['start']==r['start']
                             and x['end']==base['date'] and x['method']==r['method']),None)
                if not prefix or prefix['cents'] is None or amount is None or 'rounded' in r['method'] or r['method']=='average price':
                    r['status']='review'
                    pending.append('period crosses baseline without an exact comparable prefix')
                    continue
                amount-=prefix['cents']
                count-=prefix['count']
            if count==amount==0:
                r['status']='included'
                continue
            if not amount or count<=0 or not count<=amount<=100000*count:
                pending.append('incomplete or invalid cash/share pair')
                r['status']='review'
                continue
            r.update(status='applied',appliedCount=count,appliedCents=amount)
            applied.append(r)
    issued=sum(r['appliedCount'] for r in applied if r['kind']=='issued')
    retired=sum(r['appliedCount'] for r in applied if r['kind']=='repurchased')
    net=sum(r['appliedCents']*(1 if r['kind']=='issued' else -1) for r in applied)
    used=sum(r['count'] for r in rows if r['kind']=='repurchased' and r['status'] in ('included','applied')
             and program['start']<=r['end'] and r['start']<=program['end'])
    if base['shares']+issued-retired<=0 or cents(str(base['net']))+net<=0:
        pending.append('nonpositive capital balance')
    if max(issued,retired)>base['shares']*.5:
        pending.append('exceptional share change')
    return dict(rows=rows,issued=issued,retired=retired,cashCents=net,used=used),sorted(set(pending))


def date_number(value):
    return dt.date.fromisoformat(value).toordinal()


def update(state,items,plain,log,warn,errors=()):
    book=state.setdefault('capital',dict(history=[],versions={},current=''))
    base=state['baselines'][state['active']]
    history=list(book['history'])
    problems=list(errors)
    for item in items:
        if item['date']<START: continue
        content=plain(re.sub(r'<(script|style|ix:header)\b.*?</\1>',' ',item['body'],flags=re.S|re.I))
        try:
            new,issues=parse(item,content)
        except (ValueError,ArithmeticError):
            problems.append('Unreadable share disclosure')
            continue
        if issues:
            log(f"- Review [share disclosure]({item['url']}) · {', '.join(sorted(set(issues)))}")
        problems.extend(issues)
        for row in new:
            if row not in history: history.append(row)
    history.sort(key=lambda r:(r['end'],r['kind'],r['filed'],r['url']))
    book['history']=history
    current,pending=reconcile(history,base,state['session'],state['buyback'])
    problems.extend(pending)
    previous=book['versions'].get(book['current'],{})
    if problems:
        # Preserve last verified effects where possible, and never carry them across a rebase.
        if previous.get('basis')!=state['active']:
            book['current']=''
        for row in current['rows']:
            if row['status']=='review':
                log(f"- Review [{row['kind']} {row['start']} through {row['end']}]({row['url']}) · {row['method']}")
        book['pending']=sorted(set(problems))
        warn('Capital activity pending review. '+', '.join(book['pending']))
        return
    book.pop('pending',None)
    current['basis']=state['active']
    # Freeze the illustration at the reviewed pre-program estimate for reproducible scenarios.
    anchor=next((b for b in state['baselines'].values() if b.get('interim') and b['date']=='2026-11-30'),base)
    current['capacity']=max(0,anchor['shares']*state['buyback']['limit']//100-current['used'])
    fingerprint=hashlib.sha256(json.dumps(current,sort_keys=True).encode()).hexdigest()[:12]
    book['versions'][fingerprint]=current
    book['current']=fingerprint
    log(f"VCX share activity since {base['date']} · issued {current['issued']:,} · repurchased {current['retired']:,} · cash change ${current['cashCents']/100:,.2f}")
    for r in current['rows']:
        log(f"- [{r['start']} to {r['end']}]({r['url']}) · {r['kind']} {r['count']:,} · {r['status']} ({r['method']})")
