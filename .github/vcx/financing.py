"""Issuer-only financing observations. News search results never enter the model."""
import datetime as dt
import html
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET

# An index, permitted article prefix, and known issuer release for each company.
SOURCES={
 'oai':('OpenAI','https://openai.com/news/rss.xml','https://openai.com/index/','accelerating-the-next-phase-ai'),
 'db':('Databricks','https://www.databricks.com/press-releases-assets/sitemap/sitemap-0.xml',
       'https://www.databricks.com/company/newsroom/press-releases/','databricks-grows-80-yoy-surpasses-7b-revenue-run-rate-scales'),
 'ramp':('Ramp','https://www.prnewswire.com/news/ramp/','https://www.prnewswire.com/news-releases/',
         'ramp-reaches-60-billion-valuation-as-annualized-revenue-tops-2-billion-302909315.html'),
 'anduril':('Anduril','https://www.anduril.com/sitemap.xml','https://www.anduril.com/news/','anduril-announces-usd5b-series-h-raise'),
 'flock':('Flock Safety','https://www.flocksafety.com/sitemap.xml','https://www.flocksafety.com/blog/','flock-safety-secures-major-funding'),
 'shield':('Shield AI','https://shield.ai/wp-sitemap-posts-post-1.xml','https://shield.ai/',
           'shield-to-acquire-echodyne-in-a-transaction-valued-at-5-3-billion-and-raise-2-5-billion-at-a-28-8-billion-valuation/')
}
# Earlier rounds cannot supersede the original scenario or be counted twice.
AFTER={'ramp':'2026-09-30','db':'2026-09-30','oai':'2026-11-06','anduril':'2026-10-27'}
BOUNDS={'ramp':1000,'db':2000,'oai':10000,'anduril':1000}
DIRECT=r'\$([0-9]{1,4}(?:,\d{3})?(?:\.\d+)?)\s*(trillion|billion|million|bn|[btm])\b'
VALUATIONS=[r'\b(?:post[ -]money )?valuation (?:of|to|at|is|now stands at) '+DIRECT,
            r'\bvalu(?:ing|es) (?:the company|us|OpenAI|Ramp|Anduril|Databricks|Shield AI|Flock Safety) at '+DIRECT,
            DIRECT+r' (?:post[ -]money )?valuation\b']
FINANCE=re.compile(r'\b(?:clos(?:ed|es)|completed|raised|raises|secured|has raised|fundraise|announc(?:ed|es|ing) (?:our|its|a))\b',re.I)
NEGATIVE=re.compile(r'\b(?:potential|rumor|expects?|plans?|targets?|seek(?:ing|s)?|negotiat\w*|talks|proposed|could|would|subject to|pre[ -]money|secondary|tender offer|previously|prior round|if completed|anticipated|estimated|aims?|non.binding|considering|is raising|to raise)\b',re.I)
TOPIC=re.compile(r'\b(?:financing|investment round|fundraise|funding|series [a-z]|raise|raised|raises|capital)\b',re.I)
SLUG=re.compile(r'(?:funding|financing|fundrais|raises?[-/]|series-[a-z]-|valuation|new-capital|investment-round|strategic-investment)',re.I)

def discover(k,body):
    _,index,prefix,seed=SOURCES[k]
    if k=='oai':
        links=[]
        for item in ET.fromstring(body).findall('./channel/item'):
            url=item.findtext('link','')
            words=item.findtext('title','')+' '+item.findtext('description','')
            if SLUG.search(url) or (TOPIC.search(words) and 'valuation' in words.lower()):
                links.append(url)
    elif k=='ramp':
        links=[urllib.parse.urljoin(index,x) for x in re.findall(r'href="([^"]+)"',body)]
    else:
        links=[html.unescape(x) for x in re.findall(r'<loc>([^<]+)</loc>',body)]
        if k in ('shield','flock'):
            links.reverse()
    allowed=[u for u in dict.fromkeys(links) if u.startswith(prefix) and
             re.fullmatch(r'[a-zA-Z0-9_-]+(?:\.html)?/?',u[len(prefix):])]
    if not allowed:
        raise ValueError('issuer index changed')
    selected=[u for u in allowed if SLUG.search(u[len(prefix):]) and 'evaluation' not in u]
    if k=='db':
        selected=allowed[:2]+selected
    return list(dict.fromkeys([prefix+seed]+selected[:4]))

def stamp(k,body,text):
    iso=re.search(r'"datePublished"\s*:\s*"(20\d\d-\d\d-\d\d)',body)
    if iso:
        return dt.date.fromisoformat(iso[1])
    if k=='db':
        text=text.split('Newsroom / Press Releases')[-1]
    date=re.search(r'\b([A-Z][a-z]+ \d{1,2}, 20\d\d)\b',text[:1800])
    if date:
        return dt.datetime.strptime(date[1],'%B %d, %Y').date()
    return None

def parse(k,body,today,url):
    name,_,prefix,_=SOURCES[k]
    if not url.startswith(prefix):
        return None
    text=' '.join(html.unescape(re.sub('<[^>]+>',' ',re.sub(r'<(script|style)\b.*?</\1>',' ',body,flags=re.S|re.I))).split())
    if k=='ramp':
        if not re.search(r'News provided by Ramp [A-Z][a-z]{2} \d{1,2}, 20\d\d',text):
            return None
        text=text.split('News provided by Ramp ',1)[1]
    if k=='anduril':
        text+=' '+' '.join(re.findall(r'"text":"([^"\\]{25,800})',body))
    if not re.search(r'\b'+re.escape(name.split()[0])+r'\b',text,re.I):
        return None
    date=stamp(k,body,text)
    if not date or date>today:
        return None
    values=set()
    for sentence in re.split(r'(?<=[.!?])\s+',text[:18000]):
        if not TOPIC.search(sentence) or NEGATIVE.search(sentence):
            continue
        if not FINANCE.search(sentence):
            continue
        if not re.search(r'\b(?:'+re.escape(name.split()[0])+r'|we|our|the company)\b',sentence,re.I):
            continue
        for pattern in VALUATIONS:
            for amount,unit in re.findall(pattern,sentence,re.I):
                number=float(amount.replace(',',''))*{'t':1000,'b':1,'m':.001}[unit.lower()[0]]
                if 0<number<=BOUNDS.get(k,1000):
                    values.add(round(number,6))
    if k=='shield' and not values:
        pending=re.findall(r'Shield is raising [^.]{0,30}(?:\.\d+)?[^.]{0,150}?Series [A-Z] funding at a \$(\d+(?:\.\d+)?) billion post-money valuation',text,re.I)
        if len(set(pending))==1:
            return {'date':str(date),'value':float(pending[0]),'url':url,'announced':True}
    if len(values)!=1:
        return None
    return {'date':str(date),'value':values.pop(),'url':url}

def update(state,today,get,attempt,log,warn):
    history=state.setdefault('financings',{})
    successful=[]
    for k,(name,index,prefix,seed) in SOURCES.items():
        urls=attempt(name+' release index',lambda:discover(k,get(index)))
        if urls:
            successful.append(k)
        candidates=[history[k]] if k in history else []
        for url in urls or [prefix+seed]:
            if k in history and url==history[k]['url'] and not history[k].get('announced'):
                continue
            item=attempt(name+' issuer release',lambda:parse(k,get(url),today,url))
            if item:
                candidates.append(item)
            time.sleep(.25)
        if not candidates:
            log(f'- {name} · no qualifying dated financing found')
            continue
        latest=max(candidates,key=lambda x:(x['date'],not x.get('announced')))
        if len({x['value'] for x in candidates if x['date']==latest['date']})!=1:
            warn(name+' conflicting financing amounts, holding previous input')
            continue
        history[k]=latest
        log(f"- [{name}]({latest['url']}) · {latest['date']} · ${latest['value']:g}B")
        if k in AFTER and latest['date']>AFTER[k]:
            state['marks'][k]=latest['value']
    state['coverage']['issuerIndexes']=successful
    if len(successful)!=len(SOURCES):
        print('::warning::Some issuer indexes were unavailable. Existing values retained where necessary.')
