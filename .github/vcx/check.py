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
nav=total/base['shares']
check(nav>0,'NAV must be positive')
discount=abs(100*(1-quotes['VCX']/nav))
expected=[f'${nav:.2f}',f'{discount:.1f}%',f"${state['official']['nav']:.2f}",f"${base['nav']:.2f}"]
print('Expected NAV, gap, reported NAV and active baseline:',expected)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    shutil.copyfile(APP,root/'app.js')
    shutil.copyfile(APP.parent/'style.css',root/'style.css')
    retired=base['shares']//10
    repurchase=(base['net']-retired*16.13)/(base['shares']-retired)
    script="""<script>
    const observed=['nav','gap','reported'].map(id=>document.getElementById(id).textContent);
    document.querySelector('[data-key="sept"]').click();
    observed.push(document.getElementById('nav').textContent);
    const change=(id,value)=>{const e=document.getElementById(id);e.value=value;e.dispatchEvent(new Event('input',{bubbles:true}));};
    change('buyPrice',16.13);
    change('buyPct',10);
    const buybackPassed=document.getElementById('nav').textContent===AFTER_BUYBACK;
    change('buyPct',10.01);
    const invalidPassed=document.getElementById('nav').textContent==='N/A';
    const historical={v:'20261214',price:14.75,ant:121.64,spcx:144.76,oai:1250,db:190,ramp:44,anduril:90,antHair:0,oaiHair:0,flock:0,other:0};
    location.hash=new URLSearchParams(historical);
    loadScenario();
    if(buybackPassed && invalidPassed && JSON.stringify(observed)===JSON.stringify(EXPECTED) && document.getElementById('nav').textContent==='$28.33')
        document.body.dataset.result='passed';
    </script>""".replace('EXPECTED',json.dumps(expected)).replace('AFTER_BUYBACK',json.dumps(f'${repurchase:.2f}'))
    page=root/'index.html'
    page.write_text((APP.parent/'index.html').read_text().replace('</body>',script+'</body>'))
    browser=os.environ.get('CHROME_BIN','google-chrome')
    result=subprocess.run([browser,'--headless','--disable-gpu','--dump-dom',page.as_uri()],capture_output=True,timeout=35,check=True)
    check(b'data-result="passed"' in result.stdout,'browser reconciliation failed')
