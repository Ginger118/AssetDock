'use strict';
// These controls only open local details or write to the clipboard after a click.
const flowers={more:0,older:0,history:false,pending:true,timer:0};
function flowerArt(){
 const bloom=(x,y,r,t,c)=>'<g transform="translate('+x+' '+y+') rotate('+t+') scale('+r+')">'+
   [0,72,144,216,288].map((a,i)=>'<path transform="rotate('+a+')" fill="'+c+'" opacity="'+(i%2?.82:1)+'" d="M0 2 C-19 -5 -14 -24 -4 -23 Q0 -22 0 -20 Q3 -25 9 -22 C18 -16 12 -2 0 2"/>').join('')+
   '<circle r="5" fill="#ffd477"/><circle r="2.5" fill="#b76a41"/></g>';
 return '<svg class="flowerArt" aria-hidden="true" viewBox="0 0 254 124" fill="none">'+
 '<circle cx="155" cy="62" r="57" fill="#f8cb82" opacity=".3"/>'+
 '<g stroke="#65816a" stroke-linecap="round"><path d="M262 127Q178 51 62 66M196 83Q187 48 152 26M135 66Q111 51 105 34M91 65Q77 69 64 84" stroke-width="2.3"/><path d="M229 100Q235 65 216 46M164 71Q150 82 132 88" stroke-width="1.7"/></g>'+
 '<path fill="#80a48d" d="M220 106q-24 -28 -57 -12q24 13 57 12 M130 65q-20 -21 -39 -15q14 14 39 15 M178 50q-4 -28 12 -43q4 30 -12 43M229 81q0 -18 20 -25q-2 17 -20 25 M84 66Q66 43 45 49q10 14 39 17"/>'+
 '<path d="M107 69Q90 71 79 96q22 -7 28 -27 M171 70q-9 -14 -31 -17q12 15 31 17 M224 91q-6 -26 -23 -24q2 19 23 24" fill="#567f68"/>'+
 bloom(154,31,.95,-18,'#ed9269')+bloom(199,69,.8,2,'#df7156')+bloom(103,33,.56,-36,'#efa67c')+bloom(59,79,.57,64,'#f0a174')+bloom(213,41,.4,34,'#ef9878')+bloom(131,85,.54,7,'#f6b082')+
 '<path fill="#ed9971" d="M13 72q16 -11 21 2q-4 7 -21 -2 M80 110q-4 -9 13 -12q3 7 -13 12M59 23q-12 -12 -18 -6q1 9 18 6"/></svg>'
}
function flowerDismiss(){
 clearTimeout(flowers.timer);
 flowers.pending=false;
 const el=$('#flowerPopup');
 el.hidden=true;el.replaceChildren()
}
function flowerOpen(){
 flowerDismiss();
 if(!S||!S.revisit.prefs.popup||page==='revisit'||modal.open||panel.open)return;
 flowers.pending=true;
 flowerRefresh()
}
function flowerRefresh(){
 const el=$('#flowerPopup'),r=S.revisit;
 if(!r.prefs.popup||page==='revisit'||!el.hidden&&el.dataset.demo!==String(S.demo))return flowerDismiss();
 if(!flowers.pending&&el.hidden)return;
 if(modal.open||panel.open)return;
 if(S.scanning&&!S.demo){el.hidden=true;flowers.pending=true;return}
 if(flowers.pending&&document.activeElement?.matches('input,textarea,select'))return;
 const card=r.cards[0],key=card?.key||'empty';
 if(!el.hidden&&el.dataset.key===key&&el.dataset.date===r.date)return;
 flowerDismiss();
 el.dataset.demo=String(S.demo);el.dataset.key=key;el.dataset.date=r.date;
 el.innerHTML='<div class="flowerCap">'+icon('flower')+' 朝花夕拾'+(S.demo?' · 示例':'')+ib('flowerHide','close','关闭本次提醒')+'</div>'+
 (card?'<p>'+card.age+' 天前，你在 '+esc(card.source)+' 聊到了这里</p><h2>'+esc(card.title)+'</h2>':
 '<h2>暂时没有搁置的对话</h2><p>还没有发现停了 '+r.prefs.days+' 天以上、留有待办的对话。</p>')+
 '<div class="flex">'+(card?bt('flowerPick','接着聊','arrow','petalBtn',card.key):'')+
 bt('flowerToday',card?'看今天的 '+Math.min(r.prefs.count,r.cards.length)+' 条':'查看朝花夕拾','','plain')+'</div>';
 el.hidden=false;
 if(!card)flowers.timer=setTimeout(flowerDismiss,6500)
}
function flowerKeywords(c){
 return '<div class="flowerWords"><small>'+icon('search')+' 搜索词</small>'+
 c.words.map((w,i)=>bt('flowerWord',w,'copy','word',c.key+'|'+i,'title="复制搜索词"')).join('')+'</div>'
}
function flowerCard(c,n,held=false,passive=false){
 const footer=held?bt('flowerRestore','恢复提醒','sync','outline',c.key):
 bt('flowerPick','接着聊','arrow','primary',c.key);
 return '<article class="card flowerCard"><div class="flowerRow"><div class="flowerNumber">'+String(n).padStart(2,'0')+'</div><div class="grow">'+
 '<div class="flowerMeta">'+esc(c.source)+(c.archive?' · 归档笔记':'')+'<i></i>'+esc(c.at)+'<i></i><strong>'+c.age+' 天前</strong>'+
 (held?'<span class="pill">'+(c.status==='done'?'已完成':esc(c.status)+' 再提醒')+'</span>':'<span class="flowerReason">'+esc(c.reason)+'</span>')+'</div>'+
 '<h2>'+esc(c.title)+'</h2><p>'+esc(c.evidence)+'</p>'+flowerKeywords(c)+'</div><div class="flowerButtons">'+footer+bt('flowerView','查看原文','','plain',c.key)+'</div></div>'+
 (held||passive?'':'<div class="flowerActions">'+bt('flowerTomorrow','明天再说','time','plain',c.key)+bt('flowerWeek','一周后提醒','','plain',c.key)+bt('flowerDone','已完成','check','plain',c.key)+'</div>')+'</article>'
}
function flowerPage(){
 const {date,prefs,cards,held,older}=S.revisit,n=Math.min(cards.length,prefs.count);
 const show=Math.min(cards.length,n+flowers.more);
 const emptyText=S.demo?'试试缩短提醒间隔，或恢复已搁置的示例。':
 S.items.length?'只在找到明显的未完成线索时推荐。可以缩短间隔，或到示例库体验。':'先接入一个会话目录。找到有后续计划的旧对话后，它会出现在这里。';
 return '<div class="flowerPage"><header class="flowerBanner">'+flowerArt()+
 '<div><div class="flowerCap">'+icon('flower')+esc(date.replaceAll('-',' / '))+(S.demo?'　示例库':'')+'</div>'+
 '<h1>朝花夕拾</h1><p>还记得上次聊到哪儿了吗？挑一件想继续的小事。</p></div></header>'+
 '<div class="between flowerHeading"><div><h2>今日拾起 <em>'+n+'</em></h2><small>已搁置至少 '+prefs.days+' 天 · 每日最多 '+prefs.count+' 条</small></div><div class="flex wrap">'+
 bt('flowerHistory',(flowers.history?'收起记录':'稍后与已完成')+' ('+held.length+')','time','plain')+
 bt('flowerSettings','提醒设置','tune','outline')+'</div></div>'+
 (flowers.history?'<section class="flowerHistory"><h3>稍后与已完成</h3>'+
 (held.length?held.map((c,i)=>flowerCard(c,i+1,true)).join(''):'<p>暂无符合当前时间范围的记录。</p>')+'</section>':'')+
 (n?cards.slice(0,n).map((c,i)=>flowerCard(c,i+1)).join(''):
 '<section class="card flowerEmpty">'+icon('flower')+'<h2>今天没有需要提醒的旧对话</h2><p>'+emptyText+'</p><div class="flex wrap">'+bt('flowerSettings','调整间隔','time','outline')+
 (S.demo?'':bt('nav','采集来源','input','outline','roots')+bt('flowerExample','用虚构示例试试','arrow','primary'))+'</div></section>')+
 (show>n?'<h3 class="flowerMoreLabel">更多未完的对话</h3>'+cards.slice(n,show).map((c,i)=>flowerCard(c,n+i+1)).join(''):'')+
 '<div class="flowerMore">'+(cards.length>show?bt('flowerMore','查看更多（还有 '+(cards.length-show)+' 条）','add','outline'):'')+
 (show>n?bt('flowerLess','收起列表','minus','plain'):'')+'</div>'+
 (older.length?'<section class="olderTalks"><div class="between wrap"><div><h3>翻看旧对话</h3><small>这些对话停了很久，没有明确的待办，不计入每日推荐。</small></div>'+
 bt('flowerOlder',flowers.older?'收起':'展开 '+older.length+' 个会话',flowers.older?'minus':'add','outline')+'</div>'+
 older.slice(0,flowers.older).map((c,i)=>flowerCard(c,i+1,false,true)).join('')+
 (flowers.older>0&&flowers.older<older.length?bt('flowerOlderMore','再看 5 条','add','plain'):'')+'</section>':'')+
 '<p class="flowerNote">依据本机已收录的最后回复和可识别的归档笔记判断。可能有遗漏，标记完成只会移出推荐。'+(S.demo?'示例库的选择与个人库分开保存。':'')+'</p></div>'
}
function flowerSettings(){
 const r=S.revisit,p=r.prefs;
 box(modal,'朝花夕拾 · 提醒设置','<div class="flowerForm"><label>至少多久没有进展<select id="flowerDays">'+[1,3,7,14,30,60,90].map(v=>option(v,v+' 天',p.days)).join('')+'</select></label>'+
 '<label>每日先看几条<select id="flowerCount">'+[1,2,3,4,5].map(v=>option(v,v+' 条',p.count)).join('')+'</select></label>'+
 '<label class="check"><input type="checkbox" id="flowerNotify" '+(p.popup?'checked':'')+'>每次打开或从托盘唤回时提醒我</label></div>'+
 '<p class="muted">仅在本机判断。新回复、后续提问或相关原件更新，会影响推荐。每天按本机日期轮换。'+(S.demo?'当前设置仅用于示例库。':'')+'</p>',bt('close','取消')+bt('flowerSave','保存设置','check','primary'))
}
function flowerContinue(c){
 const prompt='我们上次聊到了「'+c.title+'」。'+(c.evidence?'当时提到“'+c.evidence+'”。请先结合前文确认还有哪些事没做完，帮我选一件今天就能开始的。':'请帮我回顾当时的结论，再看看还有什么值得继续。');
 box(modal,'接着聊 · '+c.source,'<div class="flowerGuide"><h3>1　找回 '+esc(c.source)+' 里的原对话</h3>'+
 '<p>点击一个词复制，在 '+esc(c.source)+' 的历史对话里搜索，按 '+esc(c.at)+' 前后的日期核对。找不到时可以换个词，或回看本机原文。</p>'+
 flowerKeywords(c)+'<h3>2　把下面这段话贴回原对话</h3><textarea id="flowerPrompt" aria-label="续聊内容" rows="5" maxlength="2400">'+esc(prompt)+'</textarea>'+
 '<p>可以先改写或删去私人信息。只在点击复制后写入剪贴板，由你决定在哪里发送。</p></div>',
 bt('flowerView','查看原文','doc','outline',c.key)+bt('flowerCopy','复制续聊内容','copy','primary'))
}
async function flowerAction(k,x){
 const r=S.revisit;
 const [key,idx]=x.split('|');
 const c=[...r.cards,...r.held,...r.older].find(v=>v.key===key);
 flowerDismiss();
 switch(k){
 case 'flowerHide':return;
 case 'flowerToday':return nav('revisit');
 case 'flowerSettings':return flowerSettings();
 case 'flowerHistory':flowers.history=!flowers.history;return render(false);
 case 'flowerOlder':flowers.older=flowers.older?0:5;return render(false);
 case 'flowerOlderMore':flowers.older+=5;return render(false);
 case 'flowerMore':flowers.more+=5;return render(false);
 case 'flowerLess':flowers.more=0;return render(false);
 case 'flowerExample':S=await api('mode',{sample:true});return nav('revisit');
 case 'flowerCopy':{
  const text=$('#flowerPrompt').value.trim();
  if(!text)return note('请先填写续聊内容');
  await navigator.clipboard.writeText(text);return note('已复制，可粘贴到原对话中')
 }
 case 'flowerSave':{
  const prefs={days:Number($('#flowerDays').value),count:Number($('#flowerCount').value),popup:$('#flowerNotify').checked};
  S=await api('revisit',{action:'settings',prefs});modal.close();flowers.more=0;render();return note('已保存提醒设置')
 }
 }
 if(!c)return note('推荐已更新，请重新选择');
 if(k==='flowerPick')return flowerContinue(c);
 if(k==='flowerView'){if(modal.open)modal.close();return detail(c.id)}
 if(k==='flowerWord'){await navigator.clipboard.writeText(c.words[Number(idx)]);return note('已复制搜索词，去 '+c.source+' 搜一搜')}
 const action={flowerTomorrow:'tomorrow',flowerWeek:'week',flowerDone:'done',flowerRestore:'restore'}[k];
 if(action){
  S=await api('revisit',{action,key});render();
  note({tomorrow:'明天再提醒',week:'一周后再提醒',done:'已移到「稍后与已完成」，可随时恢复',restore:'已恢复推荐'}[action])
 }
}
