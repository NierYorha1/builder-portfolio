import test from 'node:test';import assert from 'node:assert/strict';
import {taskRelated,taskContext,historyForConversation} from './conversation-context.mjs';
import {followupMessage} from './followups.mjs';import {memoryContext} from './memory.mjs';
const records=[{title:'隐私会议',state:'submitted',dueAt:Date.now()},{title:'喝水',state:'pending',dueAt:Date.now()}];
test('ordinary conversation receives no reminder ledger or task instructions',()=>{
 for(const text of ['今天有点累，想抱抱','你喜欢什么颜色','会议结束了，好累','别总是说那件事情'])assert.deepEqual(taskContext(text,records),[]);
 assert.ok(taskRelated('我的会议提醒设置好了吗'));assert.ok(taskRelated('刚才那个设好了吗'));assert.ok(taskRelated('你记住了吗'));
});
test('task inquiry keeps accurate state but only delivery questions get receipt explanation',()=>{
 const normal=JSON.stringify(taskContext('我的提醒设置好了吗',records));assert.ok(normal.includes('已发出'));assert.ok(!normal.includes('发送接口成功'));
 const delivery=JSON.stringify(taskContext('提醒我手机收到了吗',records));assert.ok(delivery.includes('无法据此确认手机收件'));
 const specific=JSON.stringify(taskContext('喝水提醒设置好了吗',records));assert.ok(specific.includes('喝水'));assert.ok(!specific.includes('隐私会议'));
});
test('operational history is hidden only from casual model input, never mutated',()=>{
 const history=[{role:'user',content:'我喜欢蓝色'},{role:'assistant',content:'【提醒已启用】\n事项时间：明天'},{role:'assistant',content:'只是提交状态，还需要确认收到了吗'},{role:'assistant',content:'来，抱一下'}];
 const raw=structuredClone(history);assert.equal(historyForConversation(history).length,2);assert.equal(historyForConversation(history,{task:true}).length,2);assert.deepEqual(history,raw);
});
test('proactive follow-up prompt contains only the selected topic, never the inventory',()=>{
 const items=[{summary:'关闭的旧话题',status:'closed'},{summary:'未来的待办',status:'pending'}];
 const none=followupMessage(items,null).content;assert.ok(!none.includes('关闭的旧话题'));assert.ok(!none.includes('未来的待办'));
 const selected=followupMessage(items,{summary:'这次面试'}).content;assert.ok(selected.includes('这次面试'));assert.ok(!selected.includes('未来的待办'));assert.ok(!selected.includes('dueAt'));
 assert.ok(memoryContext([{text:'少说任务状态，回答简短'}]).content.includes('应在日常交流中遵循'));
});
