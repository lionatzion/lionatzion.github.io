import copy
import unittest
import capital
from refresh import plain

URL=capital.SEC+'000121390026129744/'
NOV=('From October 1, 2026 through November 30, 2026, the Fund sold a total of 226,435 Common Shares '
     'at a weighted average price of $25.62 per share under the Open Market Sale Agreement SM with Jefferies LLC. '
     'The proceeds as a result of these sales of Common Shares were $5.8 million.')
BUY='On December 15, 2026, the Fund repurchased 1,000 Common Shares at an average price of $16.25 per share.'
SALE='On December 16, 2026, the Fund issued and sold 2,000 Common Shares for gross proceeds of $50,000 and net proceeds of $49,500.'

def doc(text,name='report',form='8-K',filed='2027-01-10'):
    return dict(body='Fundrise Innovation Fund, LLC. '+text,url=URL+name+'.htm',date=filed,form=form)

def purchases(start,end,n):
    return f'From December {start}, 2026 through December {end}, 2026, the Fund repurchased {n} Common Shares for an aggregate purchase price of ${16*n}.'

class Capital(unittest.TestCase):
    def setUp(self):
        self.state=dict(session='2026-12-31',active='nov',baselines={
            'nov':dict(date='2026-11-30',shares=36473815,net=960720287.10,issued=226435,interim=True)},
            buyback=dict(start='2026-12-14',end='2027-12-13',limit=10))

    def scan(self,*items,pending=False,errors=()):
        notes=[]
        capital.update(self.state,items,plain,lambda x:None,notes.append,errors)
        self.assertEqual(bool(notes),pending,notes)
        book=self.state['capital']
        return book['versions'].get(book['current'])

    def test_supplement_in_baseline(self):
        v=self.scan(doc(NOV,'supplement','424B3'))
        self.assertEqual((v['issued'],v['cashCents']),(0,0))
        r=v['rows'][0]
        self.assertEqual((r['count'],r['cents'],r['status']),(226435,580000000,'included'))

    def test_buy_and_sale_repeated_and_reordered(self):
        items=[doc(SALE),doc(BUY,'ex99'),doc(BUY,'other'),doc(NOV,'nov')]
        v=self.scan(*items)
        self.assertEqual((v['issued'],v['retired'],v['cashCents'],v['capacity']),(2000,1000,3325000,3646381))
        saved=copy.deepcopy(self.state)
        self.scan(*reversed(items))
        self.assertEqual(saved,self.state)

    def test_new_report_supersedes_only_covered_activity(self):
        old=self.scan(doc(BUY),doc(SALE))
        self.state['baselines']['new']=dict(date='2026-12-15',net=960704037.10,shares=36472815)
        self.state['active']='new'
        v=self.scan()
        self.assertEqual((v['issued'],v['retired'],v['cashCents'],v['used']),(2000,0,4950000,1000))
        self.assertEqual(old['retired'],1000)
        self.state['baselines']['close']=dict(date='2026-12-31',net=960753537.10,shares=36474815)
        self.state['active']='close'
        v=self.scan()
        self.assertEqual((v['issued'],v['retired'],v['cashCents'],v['used']),(0,0,0,1000))

    def test_authorization_and_investments(self):
        v=self.scan(doc('The board authorized repurchases of up to 10% of Common Shares. '
            'If the Fund repurchased 200 Common Shares on December 14, 2026 at $15 per share. '
            'On December 15, 2026, the Fund sold 10 Common Shares of Another Inc. at $45 per share. '
            'On December 16, 2026, the Fund purchased 20 Common Shares at $12 per share.'))
        self.assertEqual(v['rows'],[])

    def test_future_date_deferred(self):
        self.state['session']='2026-12-14'
        v=self.scan(doc(BUY))
        self.assertEqual(v['retired'],0)
        self.state['session']='2026-12-15'
        self.assertEqual(self.scan()['retired'],1000)

    def test_month_and_cost(self):
        v=self.scan(doc('During the month of December 2026, the Fund repurchased 15,000 of its Common Shares at $15 per share for a total cost of $225,015.'))
        self.assertEqual((v['retired'],v['cashCents'],v['used']),(15000,-22501500,15000))

    def test_disjoint_and_containing(self):
        self.assertEqual(self.scan(doc(purchases(14,16,100)),doc(purchases(17,18,200)))['retired'],300)
        v=self.scan(doc(purchases(14,18,300)))
        self.assertEqual((v['retired'],v['used'],v['cashCents']),(300,300,-480000))
        self.assertEqual(sum(row['status']=='covered' for row in v['rows']),2)

    def test_reject_small_cumulative_total(self):
        self.scan(doc(purchases(14,16,100)),doc(purchases(17,18,200)),doc(purchases(14,18,250)),pending=True)

    def test_overlap_hold(self):
        old=self.scan(doc(purchases(14,16,100)))
        self.assertEqual(old,self.scan(doc(purchases(16,18,200)),pending=True))

    def test_exact_prefix_only(self):
        self.state['baselines']['exact']=dict(date='2026-12-16',net=950000000,shares=36000000)
        self.state['active']='exact'
        self.scan(doc(purchases(14,18,300)),pending=True)
        v=self.scan(doc(purchases(14,16,120)))
        self.assertEqual((v['retired'],v['cashCents'],v['used']),(180,-288000,300))

    def test_no_subtraction_of_rounded_prefix(self):
        self.scan(doc(NOV),doc(NOV.replace('November 30','December 31').replace('226,435','230,000')),pending=True)

    def test_conflict_then_amendment(self):
        old=self.scan(doc(BUY))
        other=BUY.replace('1,000','1,050')
        self.assertEqual(old,self.scan(doc(other,'different'),pending=True))
        v=self.scan(doc(other,'amend','8-K/A'))
        self.assertEqual(v['retired'],1050)
        self.assertEqual(old['retired'],1000)

    def test_amendment_to_interim_input(self):
        self.scan(doc(NOV))
        self.scan(doc(NOV.replace('226,435','226,535'),'amend','8-K/A'),pending=True)

    def test_missing_cash_or_date_or_source(self):
        old=self.scan(doc(SALE))
        self.assertEqual(self.scan(errors=['Unavailable filing'],pending=True),old)
        self.assertEqual(self.scan(doc('the '+BUY.split(', the ')[-1]),pending=True),old)
        self.assertEqual(self.scan(doc(BUY.split(' at an')[0]+'.'),pending=True),old)
        self.scan(doc(BUY))
        self.assertEqual(self.scan()['retired'],1000)

    def test_unsafe_documents(self):
        self.scan(dict(doc(BUY),url='https://example.com/8k.htm'),pending=True)
        self.scan(doc(BUY, filed='2026-12-01'),pending=True)
        self.scan(doc(BUY.replace('per share.', 'per share for a total cost of $1,300.')),pending=True)

    def test_multiple_actions_same_sentence(self):
        self.scan(doc('On December 16, 2026, the Fund sold 500 Common Shares and repurchased 100 Common Shares at $12 per share.'),pending=True)

    def test_passive_execution(self):
        v=self.scan(doc('On December 17, 2026, 200 Common Shares were repurchased by the Fund at an average purchase price of $15.21.'))
        self.assertEqual((v['retired'],v['cashCents']),(200,-304200))

    def test_no_noncash_issuance_or_approximate_count(self):
        self.scan(doc('On December 17, 2026, the Fund issued 100 Common Shares in exchange for assets at $25 per share.'),pending=True)
        self.scan(doc('On December 17, 2026, the Fund repurchased approximately 1,000 shares.'),pending=True)

    def test_short_form_purchase(self):
        v=self.scan(doc('On December 16, 2026, the Fund repurchased 5,000 shares for $16 per share.'))
        self.assertEqual((v['retired'],v['cashCents']),(5000,-8000000))
