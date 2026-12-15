// Temporary, authenticated installation entry point. Remove its route after verification.
import {CloseClock as Timer} from './worker.mjs'
export class CloseClock extends Timer {
  async status(start) {
    const s=this.ctx.storage
    if(start && (await s.getAlarm()===null || (await s.get('test'))?.action==='failed')) {
      await s.put('probe',true)
      await s.setAlarm(Date.now()+8000)
    }
    const wake=await s.getAlarm()
    return {next:wake && new Date(wake).toISOString(),test:await s.get('test'),last:await s.get('last')}
  }
}
export default {
  async fetch(req,env) {
    if(!env.BOOT_KEY || req.headers.get('Authorization')!=='Bearer '+env.BOOT_KEY ||
       !['POST','GET'].includes(req.method)) return new Response(null,{status:404})
    const obj=env.CLOCK.getByName('vcx')
    return Response.json(await obj.status(req.method==='POST'),{headers:{'Cache-Control':'no-store'}})
  }
}
