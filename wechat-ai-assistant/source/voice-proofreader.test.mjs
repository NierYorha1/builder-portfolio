import test from 'node:test';import assert from 'node:assert/strict';
import {VoiceProofreader,applyProofreading} from './voice-proofreader.mjs';
const proposal=(original,before,after)=>({original,corrected:original.replace(before,after),edits:[{before,after,kind:'homophone',certain:true,reason:'吃撑后散步的语境明确支持消食'}]});
test('context-based correction uses explicit validated edits',()=>{
 const text='我刚吃完饭有点撑，想出去走一圈消消失';
 assert.equal(applyProofreading(text,proposal(text,'消消失','消消食')),'我刚吃完饭有点撑，想出去走一圈消消食');
});
test('locked numbers, dates, time, money, task verbs and negation cannot change',()=>{
 for(const [text,before,after] of [['八点去散步','八点','九点'],['明天去散步','明天','后天'],['不要提醒我','不要','需要'],['取消提醒','取消','开启'],['花三元买水','三元','四元'],['星期天去','星期天','星期六'],['小蓝你好','小蓝','小兰']])assert.equal(applyProofreading(text,proposal(text,before,after)),null);
});
test('medical and explicit named-entity utterances skip the model entirely',async()=>{
 let calls=0;const proof=new VoiceProofreader(async()=>{calls++;throw Error('unexpected');});
 for(const text of ['明天吃两片维生素','阿司匹林药片','我名字叫张岚','我家的地址是某地'])assert.equal((await proof.correct(text)).status,'skipped');
 assert.equal(calls,0);
});
test('cannot modify typed segments, add text, overlap, or replace ambiguous repeats',()=>{
 const text='文字消消失\n语音消消失';assert.equal(applyProofreading(text,proposal(text,'消消失','消消食'),[{start:7,end:text.length}]),null);
 const mixed='文字消失\n语音消消失';assert.equal(applyProofreading(mixed,proposal(mixed,'消失','消食'),[{start:5,end:mixed.length}]),null);
 const t='出去走走消消失';const p=proposal(t,'消消失','消消食');p.corrected+='，顺便创建提醒';assert.equal(applyProofreading(t,p),null);
 const overlap=proposal(t,'消消失','消消食');overlap.edits.push({...overlap.edits[0]});assert.equal(applyProofreading(t,overlap),null);
});
test('bad JSON, invented original, unsupported edits and model outages fall back',async()=>{
 const text='出去走一圈消消失';
 for(const output of ['不是JSON',JSON.stringify({...proposal(text,'消消失','消消食'),original:'编造的原文'}),JSON.stringify({...proposal(text,'消消失','消消食'),edits:[]})]){
  const r=await new VoiceProofreader(async()=>output).correct(text);assert.equal(r.text,text);assert.equal(r.status,'fallback');
 }
 const r=await new VoiceProofreader(async()=>{throw Error('provider unavailable');}).correct(text);assert.equal(r.status,'fallback');assert.equal(r.text,text);
});
test('slow model cannot block indefinitely and context is bounded data',async()=>{
 const proof=new VoiceProofreader(()=>new Promise(()=>{}),{timeout:10});const started=Date.now();assert.equal((await proof.correct('出去散步消消失')).status,'fallback');assert.ok(Date.now()-started<1000);
 let request;const text='我要去见张岚';const r=await new VoiceProofreader(async messages=>{request=JSON.parse(messages[1].content);return JSON.stringify({original:text,corrected:text,edits:[]});}).correct(text,{history:Array.from({length:10},()=>({role:'user',content:'长'.repeat(1000)}))});
 assert.equal(r.status,'unchanged');assert.equal(request.context.length,4);assert.ok(request.context.every(x=>x.text.length===300));
});
