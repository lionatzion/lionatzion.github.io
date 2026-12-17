"""Fundrise shareholder reports and explicit per-share disclosures."""
import datetime as dt
import io
import re
import subprocess
import urllib.parse

FUND='https://fundrise.com/vcx'
DATE=r'([A-Za-z]+ \d{1,2}, 20\d\d)'
NUMBER=r'(\d{1,3}\.\s?\d\d)\b'
def parse_date(text):
    return dt.datetime.strptime(text,'%B %d, %Y').date()

def parse_report(text,expected):
    body=' '.join(text.replace('\u200b','').split())
    if not re.search(r'Fundrise Innovation Fund,? LLC',body[:300],re.I):
        raise ValueError('issuer mismatch')
    period=re.search(r'(?:Six Months|Year) Ended '+DATE,body[:300],re.I)
    if not period or parse_date(period[1])!=expected:
        raise ValueError('period mismatch')
    row=re.search(r'Net Assets \$ ([\d,]+) Common shares outstanding as of '+DATE+
                  r'; unlimited shares authorized ([\d,]+) Net Asset Value Per Share \$ '+NUMBER,body,re.I)
    if not row or parse_date(row[2])!=expected:
        raise ValueError('no dated balance sheet')
    assets=int(row[1].replace(',',''))*1000
    shares=int(row[3].replace(',',''))
    price=float(row[4].replace(' ',''))
    if not (0<price<1000 and shares>0 and abs(assets/shares-price)<=.005+500/shares):
        raise ValueError('NAV does not reconcile')
    return price

def reports(today,attempt,log):
    import pypdf
    dates=sorted([dt.date(y,m,d) for y in [today.year-1,today.year] for m,d in [(3,31),(9,30)]
                  if dt.date(y,m,d)<=today],reverse=True)
    def read(d):
        kind='annual-report' if d.month==3 else 'semi-annual-report'
        url=f'https://fundrise.com/documents/innovation-fund/{kind}/{d.year+int(d.month==9)}'
        # Fundrise publishes stable report URLs redirecting to its public Sanity CDN.
        response=subprocess.run(['curl','-fsSL','--proto','=https','--max-redirs','3','--max-time','25',
                                 '--max-filesize','15000000','-w','%{url_effective}',url],
                                 capture_output=True,timeout=30,check=True).stdout
        content,sep,final=response.rpartition(b'https://')
        host=urllib.parse.urlsplit('https://'+final.decode()).hostname
        if host not in ('fundrise.com','cdn.sanity.io') or not content.startswith(b'%PDF-'):
            raise ValueError('unrecognized report')
        pdf=pypdf.PdfReader(io.BytesIO(content))
        price=parse_report(' '.join(p.extract_text() for p in pdf.pages[:20]),d)
        log(f'- [Fundrise shareholder report]({url}) · {d} NAV ${price:.2f} reconciled to assets and shares')
        return dict(date=str(d),nav=price,url=url)
    for date in dates[:2]:
        value=attempt(f'Fundrise {date} PDF',lambda:read(date))
        if value:
            return value

def notice(body,today,url=FUND):
    body=' '.join(body.replace('\u200b','').split())
    if re.search(r'Fundrise Innovation Fund|\bVCX\b',body,re.I) is None:
        return None
    nav=r'(?:NAV|net asset value)(?: \(NAV\))? per (?:common )?share'
    # 424B3 supplements put the unit after the amount, unlike balance sheets.
    patterns=[r"(?:the )?Fund[’']s (?:net asset value|NAV) as of "+DATE+
              r",? (?:is|was) \$\s?"+NUMBER+r" per (?:common )?share\b",
              nav+r' (?:as of |on )'+DATE+r'(?: was| is|:)? \$'+NUMBER,
              r'(?:on|as of) '+DATE+r', (?:the (?:Fund[’\x27]s )?)?'+nav+r' (?:was|is|of) \$'+NUMBER,
              r'(?:on|as of) '+DATE+r', NAV was \$'+NUMBER]
    found=set()
    for pattern in patterns:
        for x in re.finditer(pattern,body,re.I):
            if re.search(r'estimat|illustrat|hypothetical|projected|pro forma|expected|target',body[max(0,x.start()-55):x.start()],re.I):
                continue
            d=parse_date(x[1])
            v=float(x[2].replace(' ',''))
            if d<=today and 0<v<1000:
                found.add((str(d),v))
    if found:
        latest=max(found)
        if sum(d==latest[0] for d,_ in found)!=1:
            raise ValueError('conflicting disclosure')
        return dict(date=latest[0],nav=latest[1],url=url)

def inline_nav(body,period,url):
    """Select only USD per common share for this CIK at the filing report date."""
    contexts=set()
    for context,inner in re.findall(r'<xbrli:context\s+id="([^"]+)"[^>]*>(.*?)</xbrli:context>',body,re.I|re.S):
        if (re.search(r'<xbrli:identifier[^>]*>0*1867090</xbrli:identifier>',inner,re.I)
            and f'<xbrli:instant>{period}</xbrli:instant>' in inner
            and ('<xbrli:segment>' not in inner or 'CommonStockMember' in inner)):
            contexts.add(context)
    units=set()
    for unit,inner in re.findall(r'<xbrli:unit\s+id="([^"]+)"[^>]*>(.*?)</xbrli:unit>',body,re.I|re.S):
        if re.findall(r'<xbrli:measure>[^:]+:([\w]+)</xbrli:measure>',inner)==['USD','shares']:
            units.add(unit)
    values=set()
    for attributes,value in re.findall(r'<ix:nonFraction\b([^>]+)>([\d. ,]+)</ix:nonFraction>',body,re.I):
        attrs=dict(re.findall(r'(\w+)="([^"]+)"',attributes))
        if (attrs.get('name')=='us-gaap:NetAssetValuePerShare' and attrs.get('contextRef') in contexts
            and attrs.get('unitRef') in units and attrs.get('scale','0')=='0' and 'sign' not in attrs):
            values.add(float(value.replace(',','').replace(' ','')))
    if len(values)==1 and 0<min(values)<1000:
        return dict(date=period,nav=values.pop(),url=url)
    if values:
        raise ValueError('ambiguous tagged NAV')
