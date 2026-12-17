import datetime as dt
import json
import unittest

import baseline
import interim
import refresh
import reports


class Interim(unittest.TestCase):
    def setUp(self):
        self.day=dt.date.fromisoformat(interim.FILED)
        self.text='Fundrise Innovation Fund, LLC. The Fund’s net asset value as of November 30, 2026, is $26.34 per share of our Common Shares.'
        self.state=json.loads(refresh.PAT.search(refresh.APP.read_text())[0])
        self.month=next(b for b in self.state['baselines'].values() if b.get('reportUrl')==interim.URL)

    def test_monthly_nav(self):
        self.assertEqual(reports.notice(self.text,self.day,interim.URL),
                         dict(url=interim.URL,nav=26.34,date=interim.PERIOD))
        future=self.text.replace('November 30','December 31')
        for body in [future,self.text.replace('The Fund','Estimated value of the Fund'),
                     self.text.replace(' per share',' million'),self.text.replace('Fundrise Innovation Fund','Other fund')]:
            self.assertIsNone(reports.notice(body,self.day))
        with self.assertRaises(ValueError):
            reports.notice(self.text+self.text.replace('26.34','26.35'),self.day)

    def test_november_share_bridge(self):
        b=self.month
        self.assertTrue(b['interim'])
        self.assertEqual(b['shares'],self.state['baselines'][b['prior']]['shares']+226435)
        self.assertEqual(b['net'],960720287.10)
        self.assertAlmostEqual(b['net']/b['shares'],26.34)
        self.assertEqual(b['investments'],1120503000)
        self.assertEqual(b['holdings']['ant'],289416000)
        self.assertEqual(b['holdings']['spcx'],20667000)
        self.assertEqual(b['holdings']['oai'],93001749)
        self.assertEqual(b['holdings']['ramp'],49317000)
        self.assertEqual(b['refs'],dict(ant=106.45,spcx=137.92,db=190,ramp=60,oai=1250,anduril=90))

    def test_no_prior_uplift(self):
        s,b=self.state,self.month
        s['session']=interim.PERIOD
        self.assertEqual(baseline.delta_defaults(s,b),b['refs'])
        s['session']='2026-12-16'
        self.assertEqual(baseline.delta_defaults(s,b)['ramp'],78)

    def test_exact_report_supersedes_estimate(self):
        s,b=self.state,self.month
        s['active']=next(k for k,v in s['baselines'].items() if v==b)
        exact={k:v for k,v in b.items() if k not in ('refs','interim','prior','issued')}
        exact.update(portAcc='new',reportAcc='new',net=b['net']+1)
        baseline.activate(s,exact,lambda symbol,day:b['refs'][symbol.lower()])
        self.assertEqual(s['baselines'][s['active']]['net'],b['net']+1)
        self.assertNotIn('interim',s['baselines'][s['active']])
