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
    notices=[]
    for date,form,acc,doc,period in zip(*(rows[k] for k in ['filingDate','form','accessionNumber','primaryDocument','reportDate'])):
        if form.split('/')[0] not in {'8-K','497','497K','N-CSR','N-CSRS','424B3','N-2','N-2ASR'}:
            continue
        days=240 if form.split('/')[0] in ('N-CSR','N-CSRS') else 120
        if not str(today-dt.timedelta(days=days))<=date<=str(today):
            continue
        if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',acc) or not re.fullmatch(r'[\w.-]+\.html?',doc):
            continue
        url=f'https://www.sec.gov/Archives/edgar/data/1867090/{acc.replace("-","")}/{doc}'
        try:
            body=fetch(url,email)
            notices.append(dict(url=url,date=date,body=body,form=form,period=period))
        except Exception as error:
            print('::warning::SEC document unavailable '+str(getattr(error,'code',type(error).__name__)))
        if len(notices)>=6:
            break
    (root/'notices.json').write_text(json.dumps(notices))
    print('Read',len(notices),'recent fund documents')

if __name__=='__main__':
    root=Path(os.environ['RUNNER_TEMP'])/'vcx-sec'
    root.mkdir(mode=0o700,exist_ok=True)
    collect(root,os.environ.pop('SEC_CONTACT_EMAIL','').strip())
