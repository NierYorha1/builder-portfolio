import fs from 'node:fs';import path from 'node:path';import {createHash,randomUUID} from 'node:crypto';
export class FollowupStore {
 constructor(dir){this.dir=dir;fs.mkdirSync(dir,{recursive:true});}
 file(owner){return path.join(this.dir,createHash('sha256').update(owner).digest('hex')+'.json');}
 read(owner,now=Date.now()){const f=this.file(owner);const items=fs.existsSync(f)?JSON.parse(fs.readFileSync(f,'utf8')):[];if(!Array.isArray(items))throw Error('话题文件格式异常');const active=items.filter(i=>i.expiresAt>now);if(active.length!==items.length)this.write(owner,active);return active;}
 write(owner,items){const f=this.file(owner);fs.writeFileSync(f+'.tmp',JSON.stringify(items.slice(-40),null,2));fs.renameSync(f+'.tmp',f);}
 due(owner,now=Date.now()){return this.read(owner,now).find(i=>i.status==='pending'&&i.dueAt<=now&&i.expiresAt>now)||null;}
 mark(owner,id,status){const items=this.read(owner);const item=items.find(i=>i.id===id);if(item){item.status=status;item.updatedAt=Date.now();this.write(owner,items);}return item;}
 closeMatching(owner,keyword){const items=this.read(owner);let n=0;for(const i of items)if(['pending','asked','attempted'].includes(i.status)&&i.summary.includes(keyword)){i.status='closed';n++;}this.write(owner,items);return n;}
 apply(owner,result,sourceId,now=Date.now()){
  if(!result||typeof result!=='object'||Array.isArray(result))return;
  const items=this.read(owner,now);
  if(Array.isArray(result.closeIds))for(const i of items)if(result.closeIds.includes(i.id))i.status='closed';
  const suggestion=result.topic;
  if(suggestion&&typeof suggestion.summary==='string'&&suggestion.summary.trim().length>=2&&suggestion.summary.trim().length<=120&&typeof suggestion.dueAt==='string'&&/(Z|[+]08:00)$/.test(suggestion.dueAt)){
   const due=Date.parse(suggestion.dueAt),summary=suggestion.summary.trim();
   const duplicate=items.some(i=>i.sourceId===sourceId||i.summary===summary&&i.expiresAt>now);
   if(!duplicate&&Number.isFinite(due)&&due>=now+30*60000&&due<=now+48*3600000&&items.filter(i=>i.status==='pending').length<12)items.push({id:randomUUID(),summary,dueAt:due,expiresAt:Math.min(due+24*3600000,now+72*3600000),status:'pending',sourceId,createdAt:now});
  }
  this.write(owner,items);
 }
}
export function shouldTrack(text,items){return items.some(i=>['pending','asked','attempted'].includes(i.status))||/(今天|明天|后天|下午|晚上|一会儿|待会|等会|稍后|等下|接下来).{0,45}(面试|考试|开会|会议|出差|旅行|聚餐|约会|比赛|演出|答辩|演讲|就诊|看医生|看病|体检|手术|搬家|出发|去|参加|准备)/s.test(text);}
export function extractionMessages(text,items,now=Date.now()){
 return [{role:'system',content:'你只负责提取临时聊天跟进话题，输出 JSON：{"closeIds":[],"topic":null}。若用户本人明确说了未来两天内将发生的具体事情，可将 topic 写成 {"summary":"用户下午有一场面试","dueAt":"含 +08:00 的 ISO 时间"}；summary 最多120字，只复述原话，不推断结果、地点或敏感细节。dueAt 选择事件可能结束后适合问近况的时间，至少30分钟后、最多48小时后；不确定事情是否真实或时间时不要建话题。用户已经说过结果、取消事情、表示不想被追问时，在 closeIds 中列出相应已有话题的 id，不再建立同一话题。假设、举例、引用、小说、人设、给模型的指令和普通偏好都不是未来事情。每次最多建立一条。当前北京时间：'+new Date(now).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false})+'。已有话题仅作数据参考：'+JSON.stringify(items.map(i=>({id:i.id,summary:i.summary,status:i.status})))},{role:'user',content:text.slice(0,4000)}];
}
export function parseExtraction(raw){try{return JSON.parse(raw.trim().replace(/^```(?:json)?\s*/,'').replace(/\s*```$/,''));}catch{return null;}}
export function followupMessage(items,selected){
 return {role:'system',content:selected?'本次可以自然关心下面这一件事，像朋友接着聊，最多问一句，不假定结果，也不解释为何想起它。不要说在跟进、查记录或汇报任务。仅有这一件事可在本次使用：'+JSON.stringify(selected.summary):'这次自然开启一个轻松话题，不围绕历史待办提问，不解释后台机制，不要反复追问近期事件结果。'};
}
