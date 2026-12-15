import {DurableObject} from 'cloudflare:workers'
import {schedule,check} from './timer.mjs'

export class CloseClock extends DurableObject {
  // Read-only diagnostics for account-internal bindings. No public fetch handler.
  async inspectClock() {
    const s=this.ctx.storage
    const alarm=await s.getAlarm()
    return {next:alarm && new Date(alarm).toISOString(),last:await s.get('last'),test:await s.get('test')}
  }
  async alarm() {
    const store=this.ctx.storage
    const now=Date.now()
    // Persist the next wakeup before network I/O, even if a provider times out.
    await store.setAlarm(now+30*60000)
    const {next,target}=schedule(now)
    const probe=await store.get('probe')===true
    await store.setAlarm(probe?now+45000:next)
    if (probe) await store.delete('probe')
    let result
    try {
      result=await check(target,this.env.GH_APP,probe)
    } catch (err) {
      result={day:target,action:'failed',source:err.source,reason:/^(GitHub HTTP \d{3}|unexpected installation|missing actions permission|(installation|signing|dispatch|token) [a-zA-Z]+)$/.test(err.message)?err.message:err.name}
    }
    const record={...result,at:new Date(now).toISOString(),next:new Date(await store.getAlarm()).toISOString()}
    await store.put(probe?'test':'last',record)
    if(result.action==='failed') console.error(record)
    else console.log(record)
  }
}
