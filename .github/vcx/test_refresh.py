import datetime as dt
import unittest
import refresh as r

class TestRefresh(unittest.TestCase):
    def test_sessions(self):
        for d in ('2026-12-25','2027-01-01','2027-03-26','2027-07-05','2027-11-25','2027-12-24','2027-12-26'):
            self.assertFalse(r.trading(dt.date.fromisoformat(d)))
        for d in ('2026-12-24','2027-12-31','2027-11-26','2028-01-03'):
            self.assertTrue(r.trading(dt.date.fromisoformat(d)))
        now=dt.datetime(2026,12,14,15,59,tzinfo=r.NY)
        self.assertEqual(str(r.target(now,True)),'2026-12-11')
        with self.assertRaises(ValueError):r.target(now,False)
        self.assertEqual(str(r.target(now.replace(hour=17),False)),'2026-12-14')
    def test_consensus(self):
        self.assertEqual(r.consensus([1,1,None]),1)
        for values in [[1,1,'split'],[1,2,None],[None,None,None],[2,3,4]]:
            with self.assertRaises(ValueError):r.consensus(values)
    def test_nav(self):
        today=dt.date(2026,12,14)
        self.assertIsNone(r.fund_nav('NAV is estimated at $95.00',today))
        self.assertIsNone(r.fund_nav('NAV per share on December 31, 2026 was $90.00',today))
        self.assertEqual(r.fund_nav('NAV per share as of September 30, 2026 was $22.33',today)['nav'],22.33)
        row={'form':'N-CSRS','end':'2026-09-30','filed':'2026-11-27','val':22.33,'accn':'0001999371-26-026416'}
        data={'cik':1867090,'facts':{'us-gaap':{'NetAssetValuePerShare':{'units':{'USD/shares':[row]}}}}}
        self.assertEqual(r.nav_fact(data,today)['nav'],22.33)
        data['cik']=5
        with self.assertRaises(ValueError):r.nav_fact(data,today)
    def test_history(self):
        table='<title>VCX History</title>'+''.join('<tr>'+''.join('<td>'+x+'</td>' for x in row)+'</tr>' for row in [['Date','Open','High','Low','Close','Change','Volume'],['Dec 11, 2026','14','16','13','14.75','1%','10,000']])
        self.assertEqual(r.history(table,'VCX',dt.date(2026,12,11)),14.75)
        with self.assertRaises(ValueError):r.history(table,'ANT',dt.date(2026,12,11))
        with self.assertRaises(ValueError):r.history(table,'VCX',dt.date(2026,12,14))

class TestSources(unittest.TestCase):
    today=dt.date(2026,12,14)
    def test_pdf(self):
        doc=('Fundrise Innovation Fund, LLC Semi-Annual Report For the Six Months Ended September 30, 2026 '
             'Net Assets $ 809,499 Common shares outstanding as of September 30, 2026; unlimited shares authorized '
             '36,247,380 Net Asset Value Per Share $ 22. 33')
        d=dt.date(2026,9,30)
        self.assertEqual(r.reports.parse_report(doc,d),22.33)
        for bad in [doc.replace('Innovation','Other'),doc.replace('22. 33','33.45'),doc.replace('36,247,380','123')]:
            with self.assertRaises(ValueError):r.reports.parse_report(bad,d)
        with self.assertRaises(ValueError):r.reports.parse_report(doc,self.today)
    def test_tagged_nav(self):
        text=("""
        <xbrli:context id="fund"><xbrli:identifier>0001867090</xbrli:identifier>
        <xbrli:instant>2026-09-30</xbrli:instant></xbrli:context>
        <xbrli:unit id="u"><xbrli:measure>iso4217:USD</xbrli:measure>
        <xbrli:measure>xbrli:shares</xbrli:measure></xbrli:unit>
        <ix:nonFraction name="us-gaap:NetAssetValuePerShare" contextRef="fund" unitRef="u">22.33</ix:nonFraction>""")
        def parse(s):return r.reports.inline_nav(s,'2026-09-30','https://www.sec.gov/')
        self.assertEqual(parse(text)['nav'],22.33)
        for wrong in [text.replace('1867090','9876543'),text.replace('USD','EUR'),text.replace('2026-09','2025-09')]:
            self.assertIsNone(parse(wrong))
        with self.assertRaises(ValueError):parse(text+text.replace('22.33','40.00'))
    def test_notice(self):
        doc='Fundrise Innovation Fund, LLC. On September 30, 2026, NAV was $22.33.'
        self.assertEqual(r.reports.notice(doc,self.today)['nav'],22.33)
        self.assertIsNone(r.reports.notice('VCX estimated NAV per share on November 30, 2026 was $30.00',self.today))
        self.assertIsNone(r.reports.notice('Other fund NAV per share on November 30, 2026 was $30.00',self.today))
        with self.assertRaises(ValueError):r.reports.notice(doc+doc.replace('22.33','20.00'),self.today)
    def test_round(self):
        url='https://www.prnewswire.com/news-releases/ramp-announces-funding.html'
        def parse(text):
            return r.financing.parse('ramp','<script>{"datePublished":"2026-10-15"}</script>News provided by Ramp Oct 15, 2026. '+text,self.today,url)
        a='Ramp announced a $1.85 billion primary financing round, valuing the company at $60 billion.'
        self.assertEqual(parse(a)['value'],60)
        for bad in ['Ramp is in talks to raise at a $60 billion valuation.',
                    'Ramp raised $10 billion in secondary financing at a $50 billion valuation.',
                    'Ramp raised $2 billion in funding at a $45 billion pre-money valuation.',
                    a+' '+a.replace('$60','$70'),'Ramp raised $10 billion.']:
            self.assertIsNone(parse(bad))
    def test_rollforward(self):
        state={'coverage':{},'marks':{}}
        def fixture(url):
            if url.endswith('/news/ramp/'):return '<a href="/news-releases/ramp-raises-capital.html">'
            if 'ramp-raises-capital' in url:return '<script>{"datePublished":"2026-10-15"}</script>News provided by Ramp Oct 15, 2026. Ramp raised $1 billion at a $60 billion valuation.'
            return ''
        from unittest.mock import patch
        with patch.dict(r.financing.SOURCES,{'ramp':r.financing.SOURCES['ramp']},clear=True),patch.object(r.time,'sleep'):
            r.financing.update(state,self.today,fixture,r.attempt,print,self.fail)
            self.assertEqual(state['marks'],{'ramp':60})
            r.financing.update(state,self.today,lambda u:fixture(u).replace('2026-10','2026-08').replace('$60','$44'),r.attempt,print,self.fail)
            self.assertEqual(state['marks'],{'ramp':60})

if __name__=='__main__':unittest.main()
