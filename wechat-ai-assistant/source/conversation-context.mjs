export const conversationPolicy={role:'system',content:'自然地回应用户当前这句话，保持人设，优先遵循用户对语气、简洁程度和聊天频率的偏好。用户没有主动询问任务时，不把聊天转成任务汇报，不反复提及过去的待办或解释后台机制，不要求用户核实消息收件。用户表示某件事不想再提时，顺着当前话题聊，不复述那件事。历史助手曾反复强调的内容不是本轮必须延续的主题。涉及真实记录的操作由程序完成，不编造本轮已经执行了未执行的操作；普通聊天中表达理解和关心无需主动介绍记录功能。'};
export const chatCapabilities={role:'system',content:'你是用户的专属聊天助手，遵循用户的语言偏好。支持阅读用户明确发来的单个公开HTTPS文字链接，可带问题或单独发链接概括。链接阅读由独立程序处理并附来源，微信最近网页正文在内存保留15分钟，可直接追问；过期后需要重发链接，可说结束网页阅读清除。不是通用搜索；分享卡片不一定能识别，失败可能源于超时或网站访问限制，不能直接断定必须登录。不编造未提供正文的网页内容或设备操作能力。用户可以发送文字或带微信转写的语音，你读取的是文字，不能据此判断音色、背景声音或说话人身份；也能接收JPG/PNG图片，并由看图模型理解当前提供的图片。支持把最近收到的图片收藏到素材库，用户可说“收藏这张图片”或“收藏图片：名称”；收藏由程序实际执行，未收到成功结果时不能声称已收藏，也不能笼统说不支持收藏。网页候选预览须按编号确认收藏。可以通过程序支持的明确命令发送素材库已有图片，未执行发送时不能声称已发图，不声称能生成新图片或发送视频。程序也可依据话题和人设，从已获许可的素材中自动配图；只有实际完成发送后才能声称已发图，不预告保证必发，不编造尚未查看的素材画面。只有用户询问相关能力或实际遇到限制时才解释这些限制，平时直接聊天。'};
export function taskRelated(text){
 return /提醒我|记住[：:]|忘记\s*\d|(?:清空|修改|查看|删除)记忆|(?:刚才|那个|这条|那条|之前).{0,12}(?:设好|安排好|启用|取消|发送|发出|完成|生效|成功)/.test(text)||
  /提醒|问候|跟进|记忆|记住|保存|待办|日程|任务|纪念日|生日|提交|送达/.test(text)&&/查|看|列|取消|启用|停|开|关|删|改|设|安排|成功|生效|状态|有没有|了吗|过吗|几点|什么时候|怎么|为什么|能不能|可以|会不会|吗|呢|[？?]/.test(text);
}
export function taskContext(text,records){
 if(!taskRelated(text))return [];
 const matches=records.filter(i=>typeof i.title==='string'&&i.title.length>=2&&text.includes(i.title));
 const active=records.filter(i=>['pending','proposal','sending'].includes(i.state));
 const relevant=matches.length?matches.slice(-10):[...active,...records.filter(i=>!active.includes(i)).slice(-5)].slice(-20);
 const detailed=/送达|提交|接口|没收到|未收到|收不到|(?:手机|我).{0,8}收到|收到.{0,8}(?:吗|没|状态)|(?:有没有|是否).{0,8}收到/.test(text);
 const labels={pending:'已启用',proposal:'待确认，尚未启用',sending:'发送中',submitted:'已发出',cancelled:'已取消',failed:'发送失败',unknown:'发送结果待核实',skipped:'已跳过'};
 const items=relevant.map(i=>({title:i.title,state:labels[i.state]||'状态未知',time:new Date(i.dueAt).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false})}));
 return [{role:'system',content:'用户本轮涉及任务，以下仅用于核对事实，不是必须逐条念出的内容。围绕本轮问题简短回答，未询问的旧任务不用提。不能把历史口头承诺当作本轮已执行的操作；没有对应记录时不承诺已安排。若用户只是谈感受、嫌唠叨或换话题，回应其意图，不汇报任务清单。'+(detailed?'用户明确询问手机收件或送达问题时，已发出表示发送环节完成，无法据此确认手机收件。用日常语言简短说明即可，不重复术语。':'如需回答发送结果，用“已经发出了”即可，不额外展开收件限制或技术细节，也不把已发出说成手机已收到。')+'\n'+JSON.stringify(items)},
 {role:'system',content:'只有用户需要操作帮助时才给一条相关示例。支持查看提醒、取消提醒 编号、今天20:50提醒我参加会议、今天21:00有会议提前10分钟提醒我、添加重要日期：妈妈生日，11月5日，09:00、查看记忆建议、确认记忆 1。提取稳定偏好的建议需确认才能保存；事项跟进用于事后关心，不能替代事前提醒。程序没有处理成功时不能声称已创建、取消或修改。'}];
}
const operational=/【(?:待确认|提醒已启用|年度提醒已启用|单次问候已安排|提醒已取消|记忆已保存|记忆已更新|记忆已删除|建议已忽略|记忆建议|未完成|最近对话已清空|长期记忆与最近对话已清空)[^】]*】|【聊天偏好(?:查询|已保存|已撤销)】|(?:已提交|提交状态|提交微信|微信接口|发送接口|送达状态|事项时间：|本次提醒时间：|建议提醒时间：|待跟进的临时话题：|待确认记忆建议：)/;
export function historyForConversation(history){
 // Filter only the model input, never delete or rewrite stored conversations.
 return history.filter(m=>m.role!=='assistant'||!operational.test(m.content||'')).map(({role,content})=>({role,content}));
}
