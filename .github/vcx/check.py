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

marks={'db':190,'oai':1250,'ramp':44,'anduril':90}|state['marks']
values=[(173.628474,quotes['ANT'],58.90095),(22.33025,quotes['SPCX'],150.86),
        (71.236,marks['oai'],852),(127.598526,marks['db'],190),(36.98796,marks['ramp'],44),(26.824377,marks['anduril'],90)]
nav=(809.49866689+sum(v*(price/ref-1) for v,price,ref in values))/36.24738
check(nav>0,'NAV must be positive')
discount=abs(100*(1-quotes['VCX']/nav))
expected=[f'${nav:.2f}',f'{discount:.1f}%',f"${state['official']['nav']:.2f}",'$22.33']
print('Expected NAV, gap, reported NAV and September baseline:',expected)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    shutil.copyfile(APP,root/'app.js')
    shutil.copyfile(APP.parent/'style.css',root/'style.css')
    script="""<script>
    const observed=['nav','gap','reported'].map(id=>document.getElementById(id).textContent);
    document.querySelector('[data-key="sept"]').click();
    observed.push(document.getElementById('nav').textContent);
    const historical={v:'20261214',price:14.75,ant:121.64,spcx:144.76,oai:1250,db:190,ramp:44,anduril:90,antHair:0,oaiHair:0,flock:0,other:0};
    location.hash=new URLSearchParams(historical);
    loadScenario();
    if(JSON.stringify(observed)===JSON.stringify(EXPECTED) && document.getElementById('nav').textContent==='$28.33')
        document.body.dataset.result='passed';
    </script>""".replace('EXPECTED',json.dumps(expected))
    page=root/'index.html'
    page.write_text((APP.parent/'index.html').read_text().replace('</body>',script+'</body>'))
    browser=os.environ.get('CHROME_BIN','google-chrome')
    result=subprocess.run([browser,'--headless','--disable-gpu','--dump-dom',page.as_uri()],capture_output=True,timeout=35,check=True)
    check(b'data-result="passed"' in result.stdout,'browser reconciliation failed')
