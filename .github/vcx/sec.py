"""Collect only public SEC data. The private header is isolated to this step."""
import datetime as dt
import json
import os
import re
import time
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def fetch(url, email):
    if not url.startswith(('https://data.sec.gov/', 'https://www.sec.gov/Archives/edgar/data/1867090/')):
        raise ValueError('unexpected SEC URL')
    time.sleep(.55)
    req=urllib.request.Request(url,headers={'User-Agent':'Ryan Scarborough VCX Research '+email,
                                             'Accept':'application/json' if url.endswith('.json') else 'text/html'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=20) as response:
        return response.read(16_000_000).decode('utf-8','replace')

def collect(root,email):
    if not re.fullmatch(r'[^\s@]+@[^@\s]+\.[^@\s]+',email):
        print('::warning::No valid SEC contact configured')
        return
    today=dt.datetime.now(ZoneInfo('America/New_York')).date()
    for name,path in [('submissions','submissions/'),('facts','api/xbrl/companyfacts/')]:
        try:
            data=json.loads(fetch('https://data.sec.gov/'+path+'CIK0001867090.json',email))
            if int(data['cik'])!=1867090:
                raise ValueError('wrong CIK')
            if name=='facts':
                data=data['facts']['us-gaap']['NetAssetValuePerShare']['units']['USD/shares']
                print('Available NAV forms',sorted(set(f['form'] for f in data)))
                data={'cik':1867090,'facts':{'us-gaap':{'NetAssetValuePerShare':{'units':{'USD/shares':data}}}}}
            (root/(name+'.json')).write_text(json.dumps(data))
            print('SEC',name,'received for CIK 1867090')
        except Exception as error:
            print('::warning::SEC '+name+' unavailable '+str(getattr(error,'code',type(error).__name__)))
    if not (root/'submissions.json').exists():
        return
    rows=json.loads((root/'submissions.json').read_text())['filings']['recent']
    # Use the latest accession per form and period. Do not silently use an
    # older version when a later amendment fails to download.
    latest={}
    for filed,form,acc,doc,period in zip(*(rows[k] for k in ['filingDate','form','accessionNumber','primaryDocument','reportDate'])):
        base=form.split('/')[0]
        if base not in {'NPORT-P','N-CSR','N-CSRS'} or not '2026-09-30'<=period<=filed<=str(today):
            continue
        if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',acc):
            continue
        kind='port' if base=='NPORT-P' else 'report'
        key=period,kind
        if key not in latest or (filed,acc)>latest[key][:2]:
            latest[key]=(filed,acc,'primary_doc.xml' if kind=='port' else doc)
    reports={}
    portfolio=[]
    for period in sorted(set(k[0] for k in latest),reverse=True)[:4]:
        for kind in ['report','port']:
            if (period,kind) not in latest:
                continue
            filed,acc,doc=latest[period,kind]
            if not re.fullmatch(r'[\w.-]+\.(?:html?|xml)',doc):
                continue
            url=f'https://www.sec.gov/Archives/edgar/data/1867090/{acc.replace("-","")}/{doc}'
            entry=dict(kind=kind,period=period,acc=acc,filed=filed,url=url)
            portfolio.append(entry)
            try:
                entry['body']=fetch(url,email)
                reports[url]=entry['body']
            except Exception as error:
                print('::warning::Portfolio document unavailable',period,kind,type(error).__name__)
        if (period,'port') in latest and (period,'report') in latest:
            break
    (root/'portfolio.json').write_text(json.dumps(portfolio))
    notices=[]
    gaps=[]
    documents=0
    for date,form,acc,doc,period in zip(*(rows[k] for k in ['filingDate','form','accessionNumber','primaryDocument','reportDate'])):
        if form.split('/')[0] not in {'8-K','497','497K','N-CSR','N-CSRS','424B3','424B2','424B5','N-2','N-2ASR'}:
            continue
        days=240 if form.split('/')[0] in ('N-CSR','N-CSRS') else 120
        if not str(today-dt.timedelta(days=days))<=date<=str(today):
            continue
        if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',acc) or not re.fullmatch(r'[\w.-]+\.html?',doc):
            continue
        if documents>=20:
            gaps.append('SEC scan limit reached')
            break
        documents+=1
        folder=f'https://www.sec.gov/Archives/edgar/data/1867090/{acc.replace("-","")}/'
        url=folder+doc
        try:
            body=reports.get(url) or fetch(url,email)
            notices.append(dict(url=url,date=date,body=body,form=form,period=period))
            if form.split('/')[0]=='8-K':
                # Only linked HTML exhibits in the same CIK and accession directory.
                links=set(re.findall(r"""href=["'](?:\./)?([a-z0-9_.-]*(?:ex[ht-]*[_.-]?99|exhibit[_.-]?99)[a-z0-9_.-]*\.html?)["']""",body,re.I))
                if len(links)>3:
                    gaps.append('SEC exhibit scan limit reached')
                for name in sorted(links-{doc})[:3]:
                    notices.append(dict(url=folder+name,date=date,body=fetch(folder+name,email),form=form,period=period))
        except Exception as error:
            if date>='2026-10-01':
                gaps.append('SEC document unavailable '+acc)
            print('::warning::SEC document unavailable '+str(getattr(error,'code',type(error).__name__)))
    (root/'capital-gaps.json').write_text(json.dumps(gaps))
    (root/'notices.json').write_text(json.dumps(notices))
    print('Read',len(notices),'recent fund documents')

if __name__=='__main__':
    root=Path(os.environ['RUNNER_TEMP'])/'vcx-sec'
    root.mkdir(mode=0o700,exist_ok=True)
    collect(root,os.environ.pop('SEC_CONTACT_EMAIL','').strip())
