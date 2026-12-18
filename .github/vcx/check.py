"""Reconcile the actual browser output to an independent NAV calculation."""
import json, os, shutil, subprocess, tempfile
from pathlib import Path
from refresh import APP, PAT, check

state=json.loads(PAT.search(APP.read_text())[0])
quotes=state['prices']
for key,amount in state['marks'].items():
    release=state['financings'][key]
    check(not release.get('announced') and amount==release['value'] and release['url'].startswith('https://'),
          'default has no matching financing release')

base=state['baselines'][state['active']]
check(round(base['net']/base['shares'],2)==base['nav'],'baseline NAV mismatch')
total=base['net']
for key,ref in base['refs'].items():
    if key in ('ant','spcx'):
        price=quotes[key.upper()] if state['session']>base['date'] else ref
    else:
        dates=state['valuationHistory'].get(key,{})
        eligible=sorted(d for d in dates if base['date']<d<=state['session'])
        price=dates[eligible[-1]] if eligible else ref
    check(price==state['defaults'][key], 'unexpected appreciation')
    total+=base['holdings'][key]*(price/ref-1)
ledger=state['capital']
version=ledger['versions'].get(ledger['current'])
if version:
    check(version['basis']==state['active'],'capital from a different portfolio')
else:
    check(not ledger['current'] and ledger.get('pending'),'missing activity snapshot')
    version=dict(rows=[],issued=0,retired=0,cashCents=0,capacity=base['shares']//10)
changes={'issued':0,'repurchased':0}
cash=0
for kind in changes:
    cutoff=base['date']
    for row in sorted(version['rows'],key=lambda r:r['start']):
        if row['kind']!=kind or row['status']!='applied': continue
        count,amount=row['count'],row['cents']
        if row['start']<=base['date']:
            prefix=next(x for x in version['rows'] if x['kind']==kind and x['start']==row['start']
                        and x['end']==base['date'] and x['method']==row['method'])
            check(cutoff==base['date'] and row['method'] in ('net','cost','gross'),'ambiguous cutoff')
            count-=prefix['count']
            amount-=prefix['cents']
        else:
            check(row['start']>cutoff,'overlapping transactions')
        check(cutoff<row['end']<=state['session'] and count==row['appliedCount']>0
              and amount==row['appliedCents']>0,'invalid transaction')
        cutoff=row['end']
        changes[kind]+=count
        cash+=amount if kind=='issued' else -amount
check((changes['issued'],changes['repurchased'],cash)==(version['issued'],version['retired'],version['cashCents']),
      'capital roll-forward mismatch')
shares=base['shares']+changes['issued']-changes['repurchased']
balance=base['net']+cash/100
nav=(total+cash/100)/shares
check(nav>0,'NAV must be positive')
discount=abs(100*(1-quotes['VCX']/nav))
expected=[f'${nav:.2f}',f'{discount:.1f}%',f"${state['official']['nav']:.2f}",f"${balance/shares:.2f}"]
print('Expected NAV, gap, reported NAV and active baseline:',expected)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    shutil.copyfile(APP,root/'app.js')
    shutil.copyfile(APP.parent/'style.css',root/'style.css')
    retired=min(shares//10,version['capacity'])
    repurchase=(balance-retired*16.13)/(shares-retired)
    script="""<script>
    const observed=['nav','gap','reported'].map(id=>document.getElementById(id).textContent);
    const sharePassed=current.remaining===EXPECTED_SHARES && Math.abs(current.net*1e6-EXPECTED_NET)<.01;
    document.querySelector('[data-key="sept"]').click();
    observed.push(document.getElementById('nav').textContent);
    const change=(id,value)=>{const e=document.getElementById(id);e.value=value;e.dispatchEvent(new Event('input',{bubbles:true}));};
    change('buyPrice',16.13);
    change('buyPct',10);
    const buybackPassed=document.getElementById('nav').textContent===AFTER_BUYBACK;
    change('buyPct',10.01);
    const invalidPassed=document.getElementById('nav').textContent==='N/A';
    // Exercise both directions even before the first actual buyback arrives.
    const savedLink=link({...currentInputs(),buyPct:0});
    function currentInputs(){return Object.fromEntries(fields.map(([key])=>[key,document.getElementById(key).valueAsNumber]));}
    ledger.versions.test={basis:snapshot.active,issued:200000,retired:100000,cashCents:330000000,
                          rows:[],capacity:51000,used:100000};
    selectBasis(snapshot.active,'test');
    const example=model({...currentInputs(),buyPct:10,buyPrice:16});
    const syntheticPassed=example.remaining===basis.shares+49000 && example.bought===51000
        && Math.abs(example.nav-(basis.net+3300000-816000)/(basis.shares+49000))<1e-8
        && Math.abs(example.rows.reduce((s,r)=>s+r[3],0)+basis.net/basis.shares-example.nav)<1e-8;
    location.hash=new URL(savedLink).hash;
    loadScenario();
    const replayPassed=current.remaining===EXPECTED_SHARES && capitalId===ledger.current;
    const historical={v:'20261214',price:14.75,ant:121.64,spcx:144.76,oai:1250,db:190,ramp:44,anduril:90,antHair:0,oaiHair:0,flock:0,other:0};
    location.hash=new URLSearchParams(historical);
    loadScenario();
    if(sharePassed && syntheticPassed && replayPassed && buybackPassed && invalidPassed && JSON.stringify(observed)===JSON.stringify(EXPECTED) && document.getElementById('nav').textContent==='$28.33')
        document.body.dataset.result='passed';
    </script>""".replace('EXPECTED_SHARES',str(shares)).replace('EXPECTED_NET',str(total+cash/100)).replace('EXPECTED',json.dumps(expected)).replace('AFTER_BUYBACK',json.dumps(f'${repurchase:.2f}'))
    page=root/'index.html'
    page.write_text((APP.parent/'index.html').read_text().replace('</body>',script+'</body>'))
    browser=os.environ.get('CHROME_BIN','google-chrome')
    # The fixture is self-contained. Isolate Chrome from other jobs and first-run traffic.
    with tempfile.TemporaryDirectory() as profile:
        result=subprocess.run([
            browser, '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
            '--disable-background-networking', '--disable-component-update', '--disable-sync',
            '--host-resolver-rules=MAP * ~NOTFOUND', '--user-data-dir='+profile,
            '--timeout=10000', '--dump-dom', page.as_uri()
        ], capture_output=True, timeout=35, check=True)
    check(b'data-result="passed"' in result.stdout,'browser reconciliation failed')
