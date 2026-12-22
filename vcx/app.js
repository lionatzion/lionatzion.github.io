'use strict';
const $ = id => document.getElementById(id);
const home = 'https://lionatzion.github.io/vcx/';
let version, basis, shares, assets, positions;
// The daily job replaces only the JSON object between these markers.
// BEGIN VCX SNAPSHOT
const snapshot = {
  "session": "2026-12-22",
  "prices": {
    "VCX": 17.67,
    "ANT": 137.85,
    "SPCX": 150.35
  },
  "fundReview": "2026-12-22",
  "companyReview": "2026-12-22",
  "official": {
    "date": "2026-11-30",
    "nav": 26.34,
    "url": "https://www.sec.gov/Archives/edgar/data/1867090/000121390026129744/ea0315502-01_424b3.htm"
  },
  "marks": {
    "ramp": 78.0
  },
  "updates": [],
  "coverage": {
    "secIndex": true,
    "secondaryIndex": false,
    "fundReport": {
      "date": "2026-09-30",
      "nav": 22.33,
      "url": "https://fundrise.com/documents/innovation-fund/semi-annual-report/2027"
    },
    "secNav": {
      "date": "2026-09-30",
      "nav": 22.33,
      "url": "https://www.sec.gov/Archives/edgar/data/1867090/000199937126026416/vcx-ncsrs_093026.htm"
    },
    "secNotice": true,
    "secFacts": true,
    "fundPage": false,
    "fundNews": true,
    "attempt": "2026-12-22",
    "issuerIndexes": [
      "oai",
      "db",
      "ramp",
      "anduril",
      "flock",
      "shield"
    ],
    "companyNews": true,
    "issuerScanComplete": true
  },
  "financings": {
    "oai": {
      "date": "2026-03-31",
      "value": 852.0,
      "url": "https://openai.com/index/accelerating-the-next-phase-ai"
    },
    "db": {
      "date": "2026-08-13",
      "value": 190.0,
      "url": "https://www.databricks.com/company/newsroom/press-releases/databricks-grows-80-yoy-surpasses-7b-revenue-run-rate-scales"
    },
    "ramp": {
      "date": "2026-12-16",
      "value": 78.0,
      "url": "https://www.prnewswire.com/news-releases/ramp-raises-3-billion-at-78-billion-valuation-to-help-businesses-save-more-money-and-get-more-done-302968806.html"
    },
    "anduril": {
      "date": "2026-05-13",
      "value": 61.0,
      "url": "https://www.anduril.com/news/anduril-announces-usd5b-series-h-raise"
    },
    "flock": {
      "date": "2025-03-13",
      "value": 7.5,
      "url": "https://www.flocksafety.com/blog/flock-safety-secures-major-funding"
    },
    "shield": {
      "date": "2026-11-05",
      "value": 28.8,
      "url": "https://shield.ai/shield-to-acquire-echodyne-in-a-transaction-valued-at-5-3-billion-and-raise-2-5-billion-at-a-28-8-billion-valuation/",
      "announced": true
    }
  },
  "baselines": {
    "20261214": {
      "date": "2026-09-30",
      "net": 809498666.89,
      "shares": 36247380,
      "nav": 22.33,
      "investments": 936391566.51,
      "lines": 73,
      "holdings": {
        "ant": 173628474.0,
        "spcx": 22330250.0,
        "db": 127598526.0,
        "anduril": 26824377.0,
        "ramp": 36987960.0,
        "flock": 24179907.0,
        "shield": 5100135.13,
        "oai": 71236000.0
      },
      "portAcc": "0001867090-26-000135",
      "reportAcc": "0001999371-26-026416",
      "portUrl": "https://www.sec.gov/Archives/edgar/data/1867090/000186709026000135/primary_doc.xml",
      "reportUrl": "https://www.sec.gov/Archives/edgar/data/1867090/000199937126026416/vcx-ncsrs_093026.htm",
      "refs": {
        "ant": 58.90095,
        "spcx": 150.86,
        "oai": 852,
        "db": 190,
        "ramp": 44,
        "anduril": 90
      }
    },
    "20261130-bc41219fc22d": {
      "date": "2026-11-30",
      "nav": 26.34,
      "net": 960720287.1,
      "shares": 36473815,
      "holdings": {
        "ant": 289416000,
        "spcx": 20667000,
        "db": 127501000,
        "anduril": 26824000,
        "ramp": 49317000,
        "flock": 24181000,
        "shield": 5100000,
        "oai": 93001749
      },
      "lines": 54,
      "investments": 1120503000,
      "interim": true,
      "issued": 226435,
      "prior": "20261214",
      "reportUrl": "https://www.sec.gov/Archives/edgar/data/1867090/000121390026129744/ea0315502-01_424b3.htm",
      "reportFiled": "2026-12-15",
      "reportAcc": "0001213900-26-129744",
      "refs": {
        "ant": 106.45,
        "spcx": 137.92,
        "oai": 1250,
        "db": 190,
        "ramp": 60.0,
        "anduril": 90
      }
    }
  },
  "valuationHistory": {
    "oai": {
      "2026-11-06": 1250
    },
    "ramp": {
      "2026-10-15": 60.0,
      "2026-12-16": 78.0
    }
  },
  "active": "20261130-bc41219fc22d",
  "defaults": {
    "ant": 137.85,
    "spcx": 150.35,
    "oai": 1250,
    "db": 190,
    "ramp": 78.0,
    "anduril": 90
  },
  "completed": "2026-12-22",
  "buyback": {
    "start": "2026-12-14",
    "end": "2027-12-13",
    "limit": 10,
    "url": "https://www.sec.gov/Archives/edgar/data/1867090/000121390026129744/ea0315502-01_424b3.htm"
  },
  "capital": {
    "history": [
      {
        "kind": "issued",
        "start": "2026-10-01",
        "end": "2026-11-30",
        "count": 226435,
        "cents": 580000000,
        "method": "gross rounded",
        "filed": "2026-12-15",
        "url": "https://www.sec.gov/Archives/edgar/data/1867090/000121390026129744/ea0315502-01_424b3.htm",
        "amended": false
      }
    ],
    "versions": {
      "c6e041b7e55f": {
        "rows": [
          {
            "kind": "issued",
            "start": "2026-10-01",
            "end": "2026-11-30",
            "count": 226435,
            "cents": 580000000,
            "method": "gross rounded",
            "filed": "2026-12-15",
            "url": "https://www.sec.gov/Archives/edgar/data/1867090/000121390026129744/ea0315502-01_424b3.htm",
            "amended": false,
            "status": "included"
          }
        ],
        "issued": 0,
        "retired": 0,
        "cashCents": 0,
        "used": 0,
        "basis": "20261130-bc41219fc22d",
        "capacity": 3647381
      }
    },
    "current": "c6e041b7e55f"
  }
};
// END VCX SNAPSHOT
function dateLabel(iso,year=true){
 return new Date(iso+'T12:00:00Z').toLocaleDateString('en-US',{month:'long',day:'numeric',year:year?'numeric':undefined,timeZone:'UTC'});
}
const closeDay=dateLabel(snapshot.session,false);
const fields = [
 ['price','VCX price ($)',snapshot.prices.VCX,.01,1000,closeDay+" default close"],
 ...Object.entries({ant:'Anthropic',spcx:'SpaceX',oai:'OpenAI',db:'Databricks',ramp:'Ramp',anduril:'Anduril'}).map(([id,name])=>{
   const listed=['ant','spcx'].includes(id);
   return [id,name+(listed?' ($/share)':' ($B)'),snapshot.defaults[id],0,id==='oai'?10000:id==='db'?2000:1000,''];
 }),
 ['antHair','Anthropic haircut (%)',0,0,100,'Reduces gains only'],
 ['oaiHair','OpenAI haircut (%)',0,0,100,'Reduces gains only'],
 ['flock','Flock impairment (%)',0,0,100,''],
 ['other','Other change ($M)',0,-800,1000,'Signed net adjustment'],
 ['buyPct','Additional buyback (%)',0,0,snapshot.buyback.limit,'0 to '+snapshot.buyback.limit+'% after disclosed trades'],
 ['buyPrice','Average price ($)',snapshot.prices.VCX,.01,1000,'Defaults to VCX close']
];
const active=snapshot.baselines[snapshot.active];
const ledger=snapshot.capital;
let activity,capitalId,capitalShares,actualCash;
const quantity=n=>n.toLocaleString('en-US');
const usd=n=>n.toLocaleString('en-US',{style:'currency',currency:'USD'});
function showActivity(archive){
 const applied=activity.issued||activity.retired;
 const estimate=activity.rows.some(r=>r.status==='applied'&&!['net','cost'].includes(r.method));
 const records=$('capitalRows');
 records.replaceChildren();
 $('capitalTitle').textContent=archive?'Archived share activity':'Disclosed share activity';
 $('capitalBalance').textContent=(basis.interim?'Est. ':'')+quantity(capitalShares)+' shares · '+dollar(assets+actualCash)+'M before valuation changes';
 $('capitalFlow').textContent=applied?'Since '+dateLabel(basis.date)+' · '+quantity(activity.issued)+' issued · '+quantity(activity.retired)+' repurchased · '+usd(activity.cashCents/100)+(estimate?' estimated net cash change':' net cash change'):'No additional transactions applied after '+dateLabel(basis.date)+'.';
 $('capitalWarning').textContent=!archive&&ledger.pending?'Review pending. The most recent verified figures for this baseline remain in use. '+ledger.pending.join('. '):'';
 $('capitalRecords').hidden=!activity.rows.length;
 const labels={included:'Already in baseline',covered:'Included in a longer period',deferred:'After latest market close',applied:'Applied after baseline'};
 for(const r of [...activity.rows].sort((a,b)=>b.end.localeCompare(a.end))){
   const li=document.createElement('li');
   const money=r.cents===null?'Cash unavailable':usd(r.cents/100)+' ('+r.method+')';
   li.append(quantity(r.count)+' '+r.kind+' · '+money+' · '+labels[r.status]);
   if(r.status==='applied'&&r.start<=basis.date)li.append(' ('+quantity(r.appliedCount)+' shares, '+usd(r.appliedCents/100)+')');
   li.append(' · ');
   evidenceLink(li,r.start===r.end?r.end:r.start+' to '+r.end,r.url);
   records.append(li);
 }
 $('capacity').textContent=capitalId?'Illustrative room after disclosed purchases in the program period · '+quantity(activity.capacity)+' shares.':'';
}
const original=snapshot.active==='20261214';
const cases={
 base:[closeDay+' model',{},'Uses '+closeDay+' closes and the private valuation inputs below.'],
 flat:snapshot.defaults.oai===active.refs.oai?['5% buyback',{buyPct:5},'Closing model with a hypothetical 5% repurchase at the VCX close.']:['No OpenAI uplift',{oai:active.refs.oai},'OpenAI remains at the report reference. Other inputs use the closing model.'],
 expanded:original?['Expanded financing',{oai:1250,anduril:90,db:232,ramp:60,other:6.5245284},'December 2026 illustration including a hypothetical $6.52M Shield AI gain.']:
   ['Public prices only',Object.fromEntries(['oai','db','ramp','anduril'].map(k=>[k,active.refs[k]])),'Private holdings stay at their reported carrying values.'],
 sept:['Baseline NAV',active.refs,'Includes disclosed share activity with no valuation adjustments. The comparison price uses the '+closeDay+' VCX close.']
};
const dollar = x => (x<0?'−':'')+'$'+Math.abs(x).toFixed(2);
const signed = x => Math.abs(x)<1e-10?'$0.00':(x>0?'+':'')+dollar(x);
const pct = x => x.toFixed(1)+'%';
const presets = [...document.querySelectorAll('[data-key]')];
const actions = [$('share'),$('copy'),$('csv')];
const names={oai:'OpenAI',db:'Databricks',ramp:'Ramp',anduril:'Anduril',flock:'Flock Safety',shield:'Shield AI'};
function evidenceLink(container,label,url){
 const a=document.createElement('a');
 if(new URL(url).protocol==='https:') a.href=url;
 a.textContent=label;
 container.append(a);
}
function selectBasis(id,c=ledger.current){
 capitalId=c;
 version=id;
 basis=snapshot.baselines[id];
 shares=basis.shares/1e6;
 assets=basis.net/1e6;
 const {refs,holdings}=basis;
 const date=dateLabel(basis.date);
 positions=Object.keys(refs).map(k=>[({ant:'Anthropic',spcx:'SpaceX'})[k]||names[k],holdings[k]/1e6,k,refs[k],({ant:'antHair',oai:'oaiHair'})[k]]);
 for(const field of fields){
   const k=field[0];
   if(Object.hasOwn(refs,k)) field[5]='Reference $'+refs[k]+(['ant','spcx'].includes(k)?'':'B');
   if(k==='flock') field[5]='Loss on '+dollar(holdings.flock/1e6)+'M';
 }
 activity=ledger.versions[c]||{issued:0,retired:0,cashCents:0,used:0,capacity:Math.floor(basis.shares*snapshot.buyback.limit/100),rows:[]};
 capitalShares=basis.shares+activity.issued-activity.retired;
 actualCash=activity.cashCents/1e8;
 const archive=version!==snapshot.active||capitalId!==ledger.current;
 showActivity(archive);
 $('basisLabel').textContent=(archive?'Archived scenario. Presets return to the latest portfolio. ':'')+'Holdings as of '+date+(basis.interim?' · Estimated share count':'')+' · Baseline NAV '+dollar(basis.nav)+'.';
 $('bridgeDay').textContent=date;
 const links=$('basisLinks');
 links.replaceChildren();
 if(basis.interim){
   const prior=snapshot.baselines[basis.prior];
   $('basisMath').textContent=date+' · Fundrise reported '+dollar(basis.nav)+' NAV and '+basis.lines+' investment rows, including grouped investments. The September count of '+prior.shares.toLocaleString('en-US')+' plus '+basis.issued.toLocaleString('en-US')+' shares sold through November gives an estimated '+basis.shares.toLocaleString('en-US')+' shares, assuming no other share changes. Multiplying by the reported NAV implies about '+dollar(assets)+'M in net assets. The supplement does not give an exact balance sheet. OpenAI uses 8.3% of the $1.121B investment total. Other modeled exposures use the disclosed dollar amounts, rounded to thousands.';
   evidenceLink(links,'November NAV, holdings and share sales',basis.reportUrl);
   links.append(' · ');
   evidenceLink(links,'September share count',prior.reportUrl);
   return;
 }
 $('basisMath').textContent=date+' · '+basis.lines+' reported positions. $'+basis.net.toLocaleString('en-US',{minimumFractionDigits:2})+' in net assets divided by '+basis.shares.toLocaleString('en-US')+' shares gives '+dollar(basis.nav)+' per share after rounding.';
 evidenceLink(links,'Shareholder report',basis.reportUrl);
 links.append(' · ');
 evidenceLink(links,'Form N-PORT',basis.portUrl.replace('primary_doc.xml','xslFormNPORT-P_X01/primary_doc.xml'));
}
function isApplied(id,f){
 return f.date>active.date && f.date<=snapshot.session && snapshot.marks[id]===f.value && snapshot.defaults[id]===f.value && active.holdings[id]>0;
}
function showSnapshot(){
 const {session,prices,fundReview,companyReview,official,updates}=snapshot;
 $('closeDate').textContent='Closing prices · '+dateLabel(session);
 $('marketDate').textContent=dateLabel(session);
 $('reviewDate').textContent=[['Filing search',fundReview],['Valuation news',companyReview]].filter(([,date])=>date).map(([label,date])=>label+' checked '+dateLabel(date)).join(' · ')||'Holdings as of September 30, 2026';
 const coverage=snapshot.coverage;
 if(coverage && $('coverage')){
   const list=[];
   if(coverage.secIndex) list.push('SEC filings');
   if(coverage.secondaryIndex) list.push('secondary filing index');
   if(coverage.secFacts) list.push('SEC structured NAV data');
   if(coverage.fundPage) list.push('Fundrise investor page');
   if(coverage.fundReport) list.push('Fundrise shareholder report');
   if(coverage.secNotice) list.push('SEC filing text');
   if(coverage.fundNews) list.push('fund news');
   if(coverage.companyNews) list.push('portfolio news');
   const status=document.createElement('p');
   status.textContent='Sources reached on '+dateLabel(coverage.attempt)+' · '+(list.join(', ')||'No current data')+'.';
   if(!coverage.secFacts && !coverage.fundReport && !coverage.secNotice && !coverage.fundPage){
     status.textContent+=' The direct NAV sources were unavailable. The reported NAV remains at its last verified date.';
   }
   $('coverage').append(status);
   const proof=document.createElement('p');
   proof.append('Reported NAV · ');
   evidenceLink(proof,dateLabel(official.date)+' at '+dollar(official.nav),official.url);
   for(const [label,fact] of [['SEC data',coverage.secNav],['Fundrise report',coverage.fundReport]]){
     if(!fact)continue;
     proof.append(' · ');
     evidenceLink(proof,label+' ('+dateLabel(fact.date)+', '+dollar(fact.nav)+')',fact.url);
   }
   $('coverage').append(proof);
 }
 if($('financings')){
   for(const [id,name] of Object.entries(names)){
     const f=snapshot.financings?.[id];
     const row=$('financings').insertRow();
     row.insertCell().textContent=name;
     if(!f){
       const empty=row.insertCell();
       empty.colSpan=3;
       empty.textContent='No qualifying release verified';
       continue;
     }
     evidenceLink(row.insertCell(),f.date,f.url);
     row.insertCell().textContent='$'+f.value+'B';
     row.insertCell().textContent=f.announced?'Announced only':isApplied(id,f)?'Default input':active.refs[id]===f.value?'Baseline':'Reference only';
   }
 }
 $('reported').textContent=dollar(official.nav);
 $('reportedDate').textContent=dateLabel(official.date);
 const bb=snapshot.buyback;
 $('buyTitle').textContent='Hypothetical buyback · up to '+bb.limit+'%';
 evidenceLink($('buyTerms'),'Board authorization',bb.url);
 $('buyTerms').append(' from '+dateLabel(bb.start)+' through '+dateLabel(bb.end)+'.');
 $('vcxClose').textContent=dollar(prices.VCX);
 $('antClose').textContent=dollar(prices.ANT);
 $('spcxClose').textContent=dollar(prices.SPCX);
 const entries=[...updates];
 if(snapshot.pendingPortfolio){
   entries.unshift({date:snapshot.pendingPortfolio,text:'Portfolio reconciliation pending. Calculations still use the '+dateLabel(active.date)+' portfolio.',url:'https://www.sec.gov/edgar/browse/?CIK=1867090&owner=exclude'});
 }
 for(const [id,value] of Object.entries(snapshot.marks)){
   const f=snapshot.financings?.[id];
   if(f && isApplied(id,f)) entries.push({date:f.date,text:names[id]+' announced a $'+value+'B valuation. The latest close scenario uses it as an assumption.'+(id==='ramp'&&original?' The September carrying value may already reflect part of this change. Set Ramp to $44B to remove the uplift.':''),url:f.url});
 }
 if(official.date>active.date) entries.unshift({date:official.date,text:'Fundrise reported NAV of '+dollar(official.nav)+'. The model uses holdings from '+dateLabel(active.date)+' pending reconciliation.',url:official.url});
 if(entries.length){
   $('news').hidden=false;
   const heading=document.createElement('h2');
   heading.textContent='Fund and portfolio updates';
   $('news').append(heading);
   for(const item of entries){
     const p=document.createElement('p'), a=document.createElement('a');
     p.textContent=dateLabel(item.date)+' · '+item.text+' ';
     if(new URL(item.url).protocol==='https:'){
       a.href=item.url;
       a.textContent='Source';
       p.append(a);
     }
     $('news').append(p);
   }
 }
}
showSnapshot();
selectBasis(snapshot.active);
document.querySelector('[data-key=flat]').textContent=cases.flat[0];
document.querySelector('[data-key=expanded]').textContent=cases.expanded[0];
let current;
function model(v){
 const rows = positions.map(([name,value,id,ref,hair])=>{
   const change=value*(v[id]/ref-1);
   return [name,value,change>0?change*(1-(v[hair]||0)/100):change];
 });
 rows.push(['Flock',basis.holdings.flock/1e6,-basis.holdings.flock/1e6*v.flock/100],['Other',null,v.other]);
 const delta=rows.reduce((sum,r)=>sum+r[2],0);
 const before=assets+delta+actualCash, beforeNav=before/(capitalShares/1e6);
 const requested=Math.floor(capitalShares*v.buyPct/100);
 const bought=Math.min(requested,activity.capacity);
 const remaining=capitalShares-bought;
 const cost=bought*v.buyPrice/1e6;
 const net=before-cost, nav=net/(remaining/1e6);
 const effect=nav-beforeNav;
 const bridge=rows.map(([name,value,d])=>[name,value,d,d/shares]);
 if(activity.issued||activity.retired) bridge.push(['Disclosed',null,actualCash,beforeNav-(assets+delta)/shares]);
 bridge.push(['Scenario',null,-cost,effect]);
 const discount=nav>0?100*(1-v.price/nav):null;
 const prices=nav>0?[50,40,35,30,25,20,10,0].map(d=>{
   const p=nav*(1-d/100);
   return [d,p,100*(p/v.price-1)];
 }):[];
 return {v,rows:bridge,requested,delta:delta+actualCash-cost,net,nav,discount,prices,bought,remaining,cost,beforeNav,effect};
}
function keyFor(v){
 return Object.keys(cases).find(k=>fields.every(([id,,def])=>v[id]===(cases[k][1][id]??def)));
}
function link(v){
 return home+'#'+new URLSearchParams({v:version,...(capitalId?{c:capitalId}:{}),...v});
}
function render(shared=false){
 $('fallback').hidden=true;
 $('status').textContent='';
 const v={};
 let error='';
 for(const [id,label,,min,max,note] of fields){
   const el=$(id);
   v[id]=el.valueAsNumber;
   el.nextElementSibling.textContent=el.validity.valid?note:'Enter '+min+' to '+max;
   if(!el.validity.valid&&!error) error=label+' must be between '+min+' and '+max+'.';
 }
 actions.forEach(b=>b.disabled=!!error);
 const key=version===snapshot.active&&capitalId===ledger.current?keyFor(v):null;
 presets.forEach(b=>b.setAttribute('aria-pressed',String(key===b.dataset.key)));
 $('mode').textContent=(shared?'Shared · ':'')+(key?cases[key][0]:'Custom scenario');
 $('explain').textContent=error||(key?cases[key][2]:'Custom values replace the preset. The buyback uses the percentage and average price entered above.');
 if(error){
   current=null;
   for(const id of ['nav','gap','assets','total','buyImpact','shareCount']) $(id).textContent='N/A';
   for(const id of ['bars','rows','prices','at','buyDetail','reportedGap']) $(id).textContent='';
   $('status').textContent=error;
   $('ticker').textContent='Check inputs ↑';
   return;
 }
 current=model(v);
 const {rows,net,nav,discount,prices,bought,remaining,cost,beforeNav,effect}=current;
 const reportedGap=100*(1-v.price/snapshot.official.nav);
 $('reportedGap').textContent=pct(Math.abs(reportedGap))+(reportedGap<0?' premium':' discount')+' at '+dollar(v.price);
 $('shareCount').textContent=(basis.interim?'Est. ':'')+remaining.toLocaleString('en-US')+' shares';
 $('buyImpact').textContent=bought?signed(effect)+' per share from buyback':'No additional buyback modeled';
 $('buyDetail').textContent=bought?bought.toLocaleString('en-US')+' shares for '+dollar(cost)+'M · '+remaining.toLocaleString('en-US')+' remaining · NAV '+dollar(beforeNav)+' → '+dollar(nav):'Authorization alone has no effect on NAV.';
 if(bought<current.requested) $('buyDetail').append(' Limited to the estimated remaining program size.');
 const kind=discount<0?'Premium to NAV':'Discount to NAV';
 $('kind').textContent=kind;
 $('nav').textContent=dollar(nav);
 $('assets').textContent=Math.abs(net)>=1000?(net<0?'−':'')+'$'+(Math.abs(net)/1000).toFixed(3)+'B':dollar(net)+'M';
 $('gap').textContent=discount===null?'N/A':pct(Math.abs(discount));
 $('at').textContent='At '+dollar(v.price);
 $('ticker').textContent='NAV '+dollar(nav)+(discount===null?'':'  ·  '+$('gap').textContent+(discount<0?' premium':' discount'))+'  ·  Share ↑';
 if(nav<=0) $('status').textContent='NAV must be positive to calculate a discount or implied prices.';
 const max=Math.max(.00001,...rows.map(r=>Math.abs(r[3])));
 $('bars').innerHTML=rows.map(([name,,,d])=>'<div class="row"><span>'+name+'</span><div class="track"><i class="'+(d<0?'loss':'')+'" style="width:'+50*Math.abs(d)/max+'%"></i></div><span>'+signed(d)+'</span></div>').join('');
 $('total').textContent=signed(nav-assets/shares);
 $('rows').innerHTML=rows.map(([name,value,d,perShare])=>'<tr><td>'+name+'</td><td>'+(value===null?'N/A':value.toFixed(3))+'</td><td>'+d.toFixed(3)+'</td><td>'+signed(perShare)+'</td></tr>').join('');
 $('prices').innerHTML=prices.map(([d,p,x])=>'<tr><td>'+d+'%</td><td>'+dollar(p)+'</td><td>'+pct(x)+'</td></tr>').join('')||'<tr><td colspan="3">Unavailable for nonpositive NAV</td></tr>';
}
function reset(k){
 selectBasis(snapshot.active);
 for(const [id,,val] of fields) $(id).value=cases[k][1][id]??val;
 render();
}
function loadScenario(){
 const q=new URLSearchParams(location.hash.slice(1));
 if(!location.hash) return reset('base');
 // Links created before buybacks keep their original per-share result.
 if(q.get('v')==='20261214' && !q.has('buyPct') && !q.has('buyPrice') && q.has('price')){
   q.set('buyPct','0');
   q.set('buyPrice',q.get('price'));
 }
 const c=q.get('c')||'';
 if((q.has('c')&&(!Object.hasOwn(ledger.versions,c)||ledger.versions[c].basis!==q.get('v')))||
    !Object.hasOwn(snapshot.baselines,q.get('v'))||q.size!==fields.length+1+Number(q.has('c'))||fields.some(([id,,,min,max])=>{
   const raw=q.get(id);
   return !raw||!/^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(raw)||Number(raw)<min||Number(raw)>max;
 })){
   reset('base');
   $('status').textContent='Invalid or outdated link. Showing the closing model.';
   return;
 }
 selectBasis(q.get('v'),c);
 fields.forEach(([id])=>$(id).value=Number(q.get(id)));
 render(true);
}
function edited(){
 if(location.hash) history.replaceState(null,'',location.pathname+location.search);
}
async function copyText(value,message){
 try{
   await navigator.clipboard.writeText(value);
   $('status').textContent=message;
 }catch{
   $('fallback').hidden=false;
   $('fallback').value=value;
   $('fallback').select();
   $('status').textContent='Select and copy the text below.';
 }
}
function download(){
 const {v,rows,net,nav,discount,prices,delta}=current;
 const data=[
  ['VCX independent scenario',version],['Holdings date',basis.date],['Holdings source',basis.portUrl||basis.reportUrl],['Share count source',basis.interim?snapshot.baselines[basis.prior].reportUrl:basis.reportUrl],['Baseline NAV',basis.nav],['Default price date',snapshot.session],['Reported NAV date',snapshot.official.date],
  ['Scenario link',link(v)],['Baseline net assets USD M',assets],['Starting shares',basis.shares],['Baseline share count and net assets',basis.interim?'Estimated':'Reconciled'],
  ['Share activity version',capitalId||'Baseline only'],['Share activity review',capitalId===ledger.current&&ledger.pending?ledger.pending.join('. '):''],
  ['New shares applied',activity.issued],['Repurchases applied',activity.retired],['Net cash change USD',activity.cashCents/100],
  ['Shares before hypothetical purchases',capitalShares],['Assets before valuation changes USD M',assets+actualCash],
  ['Illustrative remaining program shares',activity.capacity],
  ['Authorization source',snapshot.buyback.url],['Hypothetical shares repurchased',current.bought],['Cash spent USD M',current.cost],
  ['Remaining shares',current.remaining],['Pre-buyback NAV USD',current.beforeNav],['Buyback impact USD per share',current.effect],['Reported NAV USD',snapshot.official.nav],['Reported NAV source',snapshot.official.url],
  ['Scenario NAV USD',nav],['Scenario assets USD M',net],['Discount percent (negative is premium)',discount??'N/A'],
  [],['Trade','From','Through','Reported shares','Cash magnitude USD','Basis','Status','Shares applied','Cash applied USD','Filed','Source'],
  ...activity.rows.map(r=>[r.kind,r.start,r.end,r.count,r.cents===null?'':r.cents/100,r.method,r.status,r.appliedCount||0,(r.kind==='issued'?1:-1)*(r.appliedCents||0)/100,r.filed,r.url]),
  [],['Input','Value'],...fields.map(([id,label])=>[label,v[id]]),
  [],['Holding','Baseline USD M','Change USD M','Change USD per share','Reference price or USD B'],
  ...rows.map(([n,p,d,perShare],i)=>[n,p??'',d,perShare,positions[i]?.[3]??'']),
  ['Total change','',delta,nav-assets/shares],[],['Discount percent','Implied USD','Change percent'],...prices,
  [],['Company','Release date','Issuer valuation USD B','Applied to default','Source'],...Object.entries(snapshot.financings||{}).map(([id,f])=>[names[id],f.date,f.value,isApplied(id,f)?'Yes':'No',f.url]),
  [],['Hypothetical only. See methodology and source links at',home+'#sources']
 ];
 const csv=data.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(',')).join('\r\n');
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
 a.download='VCX-scenario-'+snapshot.session+'.csv';
 a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
let group;
fields.forEach(([id,label,val,min,max,note],i)=>{
 if([0,1,7].includes(i)){
   const heading=document.createElement('h3');
   heading.textContent=i===0?'Comparison price':i===1?'Holdings':'Adjustments';
   $('fields').append(heading);
 }
 if(i===0||(i%2===1 && i<11)){
   group=document.createElement('div');
   if(i)group.className='pair';
   $('fields').append(group);
 }
 const field=document.createElement('label');
 field.innerHTML=label+'<input required type="number" id="'+id+'" inputmode="'+(min<0?'text':'decimal')+'" min="'+min+'" max="'+max+'" step="any" value="'+val+'"><span>'+note+'</span>';
 (id==='buyPct'||id==='buyPrice'?$('buyFields'):group).append(field);
});
for(const id of ['fields','buyFields']) $(id).addEventListener('input',()=>{edited();render()});
presets.forEach(b=>b.onclick=()=>{edited();reset(b.dataset.key)});
$('share').onclick=()=>copyText(link(current.v),'Scenario link copied.');
$('copy').onclick=()=>{
 const {v,nav,discount}=current;
 const gap=discount===null?'Discount unavailable':pct(Math.abs(discount))+(discount<0?' premium':' discount');
 copyText('VCX | Hypothetical NAV '+dollar(nav)+' per share · '+gap+' at '+dollar(v.price)+'\nIndependent scenario based on '+dateLabel(basis.date)+' holdings.'+(basis.interim?' Estimated share count.':'')+' Shares after disclosures '+quantity(capitalShares)+'. Hypothetical purchase of '+quantity(current.bought)+' shares at '+dollar(v.buyPrice)+'. Default closes from '+dateLabel(snapshot.session)+'.\n'+link(v),'Results and link copied.');
};
$('csv').onclick=download;
function route(){
 if(['#sources','#mode'].includes(location.hash)) {
   if(!current) reset('base');
   return;
 }
 loadScenario();
}
window.addEventListener('hashchange',route);
route();
// In-page navigation keeps the current scenario fragment intact.
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',event=>{
 event.preventDefault();
 const target=document.querySelector(a.hash);
 target.tabIndex=-1;
 target.focus({preventScroll:true});
 target.scrollIntoView({block:'start'});
}));
