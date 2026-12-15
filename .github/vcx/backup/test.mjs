import test from 'node:test'
import assert from 'node:assert/strict'
import {generateKeyPairSync} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {fresh,check,slots,trading,schedule} from './timer.mjs'
const sample=readFileSync(new URL('../../../vcx/app.js',import.meta.url),'utf8')
const day=sample.match(/"session": "(.*?)"/)[1]
const make=(session,completed)=>'const snapshot = '+JSON.stringify({session,completed})+';\n// END VCX SNAPSHOT'
test('NYSE calendar 2026 through 2028 and alarm rollover',()=>{
  const holidays={2026:'0101 0119 0216 0403 0525 0619 0703 0907 1126 1225',2027:'0101 0118 0215 0326 0531 0618 0705 0906 1125 1224',2028:'0117 0221 0414 0529 0619 0704 0904 1123 1225'}
  let count=0, next
  const fmt=new Intl.DateTimeFormat('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'America/New_York'})
  for(let t=Date.UTC(2026,0,1);t<Date.UTC(2029,0,1);t+=86400000) {
    const d=new Date(t), iso=d.toISOString().slice(0,10)
    const open=d.getUTCDay()%6!==0 && !holidays[d.getUTCFullYear()].split(' ').includes(iso.slice(5).replace('-',''))
    assert.equal(trading(t),open,iso)
    if (!open)continue
    count++
    assert.deepEqual(slots(t).map(x=>fmt.format(x)),['18:12','19:42','22:42','06:42'])
    for(const slot of slots(t)) {
      if(next)assert.equal(next,slot)
      const plan=schedule(slot+3000)
      assert.equal(plan.target,iso)
      next=plan.next
    }
  }
  assert.equal(count,753)
})
test('freshness requires both matching dates, never executes JS',async()=>{
  assert.equal(fresh(sample,day),sample.includes('"completed": "'+day+'"'))
  for(const code of [make(day),make(day,'yesterday'),make('yesterday',day),'<html>',make('x','x')])assert.equal(fresh(code,day),false)
  const result=await check(day,null,false,async()=>new Response(make(day,day)))
  assert.equal(result.action,'current')
})
test('only sends credentials to GitHub for a restricted Actions token and fixed workflow',async()=>{
  const key=generateKeyPairSync('rsa',{modulusLength:2048}).privateKey.export({type:'pkcs8',format:'der'}).toString('base64')
  const app=JSON.stringify({id:123,key})
  for(const error of [true,false]){
    const calls=[]
    const stub=async(url,opts)=>{
      calls.push(url)
      assert.equal(opts.redirect,'manual')
      if (calls.length===1) {
        assert.equal(opts.headers,undefined)
        if(error)throw Error('timeout')
        return new Response(make(day,null))
      }
      assert.equal(new URL(url).origin,'https://api.github.com')
      if(calls.length===2)return Response.json({id:11,app_id:123,account:{login:'lionatzion'},repository_selection:'selected',permissions:{actions:'write'}})
      if(calls.length===3) {
        assert.deepEqual(JSON.parse(opts.body),{repository_ids:[1481658290],permissions:{actions:'write'}})
        return Response.json({token:'short',permissions:{actions:'write'}})
      }
      assert.equal(url,'https://api.github.com/repos/lionatzion/lionatzion.github.io/actions/workflows/vcx-recovery.yml/dispatches')
      assert.equal(opts.headers.Authorization,'Bearer short')
      assert.deepEqual(JSON.parse(opts.body),{ref:'main'})
      return new Response(null,{status:204})
    }
    assert.equal((await check(day,app,false,stub)).action,'recovery')
    assert.equal(calls.length,4)
  }
})
