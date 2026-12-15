"""Synthetic rollover tests. No quotes or filings here are live."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import baseline as b
import refresh

PERIOD='2026-12-31'

def filings():
    report="""Fundrise Innovation Fund, LLC (Amounts in thousands)
    Total investments, at value (Cost $200,000) $ 450,000 45.0 %
    Net Asset Value Net Assets $ 1,000,000 Common shares outstanding as of December 31, 2026;
    unlimited shares authorized 40,000,000 Net Asset Value Per Share $ 25.00
    OpenAI Group PBC (3) LLC Interest 5.0%"""
    xml="""<edgarSubmission xmlns="http://www.sec.gov/edgar/nport">
    <headerData><submissionType>NPORT-P</submissionType></headerData>
    <formData><genInfo><regCik>0001867090</regCik><regFileNumber>811-23708</regFileNumber>
    <repPdDate>2026-12-31</repPdDate></genInfo><fundInfo><totAssets>1050000000</totAssets>
    <totLiabs>50000000</totLiabs><netAssets>1000000000</netAssets></fundInfo><invstOrSecs>"""
    for name,value in [('AI Access 12, LLC',200),('Ramp Business Corp.',60),('AI-LLM, LLC',70),
                       ('Unmodeled',120),('Reverse repo',-20)]:
        xml+=f'<invstOrSec><name>{name}</name><title>{name}</title><curCd>USD</curCd><valUSD>{value*1000000}</valUSD></invstOrSec>'
    xml+='</invstOrSecs></formData></edgarSubmission>'
    return [dict(period=PERIOD,kind=k,body=v,acc='9999999999-27-000001',filed='2027-02-01',url='https://www.sec.gov/')
            for k,v in [('port',xml),('report',report)]]

class Rollover(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root=Path(self.folder.name)
        self.state=sample()
        self.files=filings()
        self.warnings=[]
    def run_scan(self):
        (self.root/'portfolio.json').write_text(json.dumps(self.files))
        b.roll(self.state,self.root,lambda s,d:100,lambda msg:None,self.warnings.append)
        return self.state['baselines'][self.state['active']]
    def test_lagging_bar(self):
        import datetime as dt
        from unittest.mock import patch
        day=dt.date(2026,12,14)
        stamp=dt.datetime(2026,12,14,16,tzinfo=refresh.NY).timestamp()
        meta=dict(symbol='ANT',currency='USD',regularMarketTime=stamp+1,regularMarketPrice=123.21)
        sample={'meta':meta,'timestamp':[stamp-23400],'indicators':{'quote':[dict(low=[117],high=[132],volume=[1000],close=[None])]}}
        with patch.object(refresh,'get',lambda url:json.dumps({'chart':{'result':[sample]}})):
            self.assertEqual(refresh.yahoo('ANT',day,day),123.21)
            for offset in [-900,3600,-86400]:
                meta['regularMarketTime']=stamp+offset
                with self.assertRaises(ValueError):refresh.yahoo('ANT',day,day)
    def test_rebase(self):
        basis=self.run_scan()
        self.assertFalse(self.warnings)
        self.assertEqual(basis['shares'],40000000)
        self.assertEqual(basis['net'],1000000000)
        self.assertEqual(basis['holdings']['oai'],50000000)
        self.assertEqual(basis['holdings']['spcx'],0)
        self.assertEqual(basis['refs']['ramp'],60)
        self.assertEqual(basis['refs']['oai'],1250)
        self.assertEqual(basis['refs']['ant'],100)
        self.assertEqual(basis['net']/basis['shares'],25)
        before=copy.deepcopy(self.state)
        self.run_scan()
        self.assertEqual(before,self.state)
        self.assertEqual(self.state['baselines'][b.FIRST]['nav'],22.33)
    def test_cutoff(self):
        self.state['valuationHistory']['ramp'][PERIOD]=72
        self.state['valuationHistory']['ramp']['2027-01-30']=90
        basis=self.run_scan()
        self.assertEqual(basis['refs']['ramp'],72)
        self.assertEqual(b.delta_defaults(self.state,basis)['ramp'],90)
        self.state['session']=PERIOD
        self.assertEqual(b.delta_defaults(self.state,basis),basis['refs'])
    def test_hold_partial(self):
        self.files.pop()
        self.assertEqual(self.run_scan()['date'],b.START)
    def test_reject_mismatches(self):
        for i,old,new in [(0,'1867090','1867091'),(0,PERIOD,'2026-06-30'),(0,'1050000000','1050000001'),
                          (1,'40,000,000','39,000,000'),(1,'450,000','440,000'),(1,'25.00','25.01'),
                          (1,'December','October')]:
            self.files=filings()
            self.files[i]['body']=self.files[i]['body'].replace(old,new)
            self.assertEqual(self.run_scan()['date'],b.START)
        self.assertEqual(len(self.warnings),7)
    def test_amendment(self):
        self.run_scan()
        first=self.state['active']
        amended={**self.files[0],'acc':'9999999999-27-000002'}
        amended['body']=amended['body'].replace('Ramp Business Corp.','Another issuer')
        self.files.append(amended)
        self.assertEqual(self.run_scan()['holdings']['ramp'],0)
        self.assertNotEqual(first,self.state['active'])
        self.assertEqual(self.state['baselines'][first]['holdings']['ramp'],60000000)
    def test_conflicting_nav(self):
        self.state['official']={'date':PERIOD,'nav':22}
        self.assertEqual(self.run_scan()['date'],b.START)
        self.assertTrue(self.warnings)
    def test_missing_reference(self):
        (self.root/'portfolio.json').write_text(json.dumps(self.files))
        b.roll(self.state,self.root,lambda s,d:0,print,self.warnings.append)
        self.assertEqual(self.state['active'],b.FIRST)
        self.assertTrue(self.warnings)

def sample():
    current=json.loads(refresh.PAT.search(refresh.APP.read_text())[0])
    return {'active':b.FIRST,'baselines':{b.FIRST:current['baselines'][b.FIRST]},
            'valuationHistory':{'oai':{'2026-11-06':1250},'ramp':{'2026-10-15':60}},'marks':{},
            'session':'2027-02-01','prices':{'ANT':110,'SPCX':135,'VCX':15},'coverage':{},
            'official':{'date':PERIOD,'nav':25}}

if __name__=='__main__':
    unittest.main()
