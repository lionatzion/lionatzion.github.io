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

if __name__=='__main__':unittest.main()
