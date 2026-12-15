const DAY = 86400000
const at = (year, month, day) => Date.UTC(year, month-1, day)
const iso = t => new Date(t).toISOString().slice(0,10)
const weekday = t => new Date(t).getUTCDay()
const sunday = (year,month) => at(year,month,1) + ((7-weekday(at(year,month,1)))%7)*DAY

// UTC midnight here labels a New York calendar date, not the instant of local midnight.
export function trading(t) {
  const date = new Date(t), y=date.getUTCFullYear(), m=date.getUTCMonth()+1, d=date.getUTCDate(), w=weekday(t)
  if (!w || w===6) return false
  if (m===1 && (d===1 || (d===2 && w===1))) return false
  if (w===1 && ((m<=2 && d>=15 && d<=21) || (m===5 && d>=25) || (m===9 && d<=7))) return false
  if (m===11 && w===4 && d>=22 && d<=28) return false
  for (const holiday of [at(y,6,19),at(y,7,4),at(y,12,25)]) {
    if (t===holiday + (weekday(holiday)===6 ? -DAY : weekday(holiday)===0 ? DAY : 0)) return false
  }
  // Gregorian Easter, minus two days for Good Friday.
  const f=Math.floor, a=y%19, b=f(y/100), c=y%100
  const h=(19*a+b-f(b/4)-f((b-f((b+8)/25)+1)/3)+15)%30
  const l=(32+2*(b%4)+2*f(c/4)-h-c%4)%7
  const n=h+l-7*f((a+11*h+22*l)/451)+114
  return t!==at(y,f(n/31),n%31+1)-2*DAY
}

// All four slots run after the clock change on any transition day.
export function slots(day) {
  const y=new Date(day).getUTCFullYear()
  const offset=day>=sunday(y,3)+7*DAY && day<sunday(y,11) ? 4 : 5
  return [18*60+12,19*60+42,22*60+42,24*60+6*60+42].map(m=>day+(m+60*offset)*60000)
}

export function schedule(now) {
  const midnight=Math.floor(now/DAY)*DAY
  let target=null
  for (let day=midnight-8*DAY;day<=midnight+10*DAY;day+=DAY) {
    if (!trading(day)) continue
    for (const time of slots(day)) {
      if (time>now) return {target,next:time}
      target=iso(day)
    }
  }
  throw Error('missing market session')
}

export function fresh(code,day) {
  const raw=code.match(/const snapshot = (\{[\s\S]*?\});\r?\n\/\/ END VCX SNAPSHOT/)
  if (!raw) return false
  try {
    const {session,completed}=JSON.parse(raw[1])
    return session===day && completed===day
  } catch { return false }
}

const github='https://api.github.com'
const repo='lionatzion/lionatzion.github.io'
const encode=bytes=>btoa(String.fromCharCode(...bytes)).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'')
const part=x=>encode(new TextEncoder().encode(JSON.stringify(x)))
async function appJWT(app) {
  const alg={name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'}
  const key=await crypto.subtle.importKey('pkcs8',Uint8Array.from(atob(app.key),c=>c.charCodeAt(0)),alg,false,['sign'])
  const now=Math.floor(Date.now()/1000)
  const text=part({alg:'RS256',typ:'JWT'})+'.'+part({iss:String(app.id),iat:now-60,exp:now+300})
  return text+'.'+encode(new Uint8Array(await crypto.subtle.sign(alg,key,new TextEncoder().encode(text))))
}

export async function dispatch(secret,request=(url,init)=>globalThis.fetch(url,init)) {
  const app=JSON.parse(secret)
  const jwt=await appJWT(app).catch(e=>{throw Error('signing '+e.name)})
  async function api(path,token,body) {
    const stage=path.endsWith('installation')?'installation':path.endsWith('access_tokens')?'token':'dispatch'
    const res=await request(github+path,{
      method:body?'POST':'GET', redirect:'manual',signal:AbortSignal.timeout(12000),
      headers:{Authorization:'Bearer '+token,'User-Agent':'vcx-close-backup',Accept:'application/vnd.github+json','Content-Type':'application/json'},
      body:body?JSON.stringify(body):undefined
    }).catch(e=>{throw Error(stage+' '+e.name)})
    if (!res.ok) throw Error('GitHub HTTP '+res.status)
    return res.status===204?{}:res.json()
  }
  const install=await api('/repos/'+repo+'/installation',jwt)
  if (!Number.isSafeInteger(install.id) || install.app_id!==app.id || install.account?.login!=='lionatzion' ||
      install.repository_selection!=='selected' || install.permissions?.actions!=='write') throw Error('unexpected installation')
  const auth=await api('/app/installations/'+install.id+'/access_tokens',jwt,
    {repository_ids:[1481658290],permissions:{actions:'write'}})
  if (!auth.token || auth.permissions?.actions!=='write') throw Error('missing actions permission')
  const result=await api('/repos/'+repo+'/actions/workflows/vcx-recovery.yml/dispatches',auth.token,{ref:'main'})
  return result.workflow_run_id || 'accepted'
}

export async function check(day,secret,probe=false,request=(url,init)=>globalThis.fetch(url,init)) {
  let current=false,source='unknown'
  try {
    const res=await request('https://lionatzion.github.io/vcx/app.js?backup='+Date.now(),
      {redirect:'manual',signal:AbortSignal.timeout(10000)})
    source=res.status
    current=res.ok && fresh(await res.text(),day)
  } catch (e) {source=e.name}
  if(current && !probe) return {day,action:'current'}
  try { return {day,action:probe?'installation-test':'recovery',run:await dispatch(secret,request)} }
  catch (e) { e.source=source; throw e }
}
