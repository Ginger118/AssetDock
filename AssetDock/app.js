'use strict';
const $ = selector => document.querySelector(selector);
const host=window.chrome?.webview||window.webkit?.messageHandlers?.assetdock;
const signal=s=>host?.postMessage(s);
const collapse=flag=>{document.body.classList.toggle('compact',flag)};
const side=$('#side'), topbar=$('#top'), main=$('#main'), panel=$('#panel'), modal=$('#modal');
const token=location.hash.slice(1)||sessionStorage.getItem('assetdock');
if(token){sessionStorage.setItem('assetdock',token);history.replaceState(null,'','/')}
const esc = s => String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const paths={
 flower:'M12 8C7-2 17-2 12 8C22 1 26 11 16 11C26 16 19 24 14 15C14 25 4 22 9 14C-2 18-1 7 8 10C1 2 11 0 12 8ZM14.5 11.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0',
 tune:'M3 7h4m5 0h9M3 17h10m5 0h3M12 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
 tree:'M3 10h5v5H3zM16 3h5v5h-5zM16 16h5v5h-5zM8 12.5h4M12 5.5v13M12 5.5h4m-4 13h4',minus:'M5 12h14',max:'M5 5h14v14H5z',restore:'M4 8h12v12H4z M8 8V4h12v12h-4',
 expand:'M9 9 4 4m0 6V4h6m5 11 5 5m0-6v6h-6',shrink:'M4 4l6 6M4 10h6V4m10 16-6-6m6 0h-6v6',
 focus:'M4 9V4h5M15 4h5v5M4 15v5h5m6 0h5v-5M9 9h6v6H9z',
 menu:'M3 4h18v16H3z M9 4v16 M12 12h6m-3-3 3 3-3 3',
 play:'M7 4l13 8-13 8z',stop:'M5 5h14v14H5z',
 hide:'M4 14v5h16v-5 M12 3v11m-5-5 5 5 5-5',power:'M12 2v10 M7 5a9 9 0 1 0 10 0',
 home:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 stack:'m12 3 10 5-10 5L2 8z M2 12l10 5 10-5 M2 16l10 5 10-5',
 time:'M3 12a9 9 0 1 0 2.4-6L3 8 M3 3v5h5 M12 7v5l3 2',
 star:'m12 2 3.1 6.4L22 9.5l-5 4.9 1.2 7L12 18l-6.2 3.4 1.2-7-5-4.9 6.9-1.1z',
 folder:'M2 6a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z M2 10h20',
 box:'M3 4h18v4H3z M5 8v12h14V8 M10 12h4',
 sync:'M20 5v5h-5 M4 19v-5h5 M4 9a8 8 0 0 1 14-3l2 4 M20 15a8 8 0 0 1-14 3l-2-4',
 input:'M4 5h16l2 10v4H2v-4z M2 14h6l2 2h4l2-2h6 M12 3v8 M9 8l3 3 3-3',
 add:'M12 5v14 M5 12h14', close:'M6 6l12 12M6 18 18 6',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6',
 download:'M12 3v12m-5-5 5 5 5-5 M4 15v5h16v-5',
 right:'m9 6 6 6-6 6', arrow:'M4 12h16m-6-6 6 6-6 6',
 code:'m7 7-5 5 5 5 M17 7l5 5-5 5 M14 4l-4 16',
 doc:'M5 3h9l5 5v13H5z M14 3v6h5 M9 13h6 M9 17h4',
 sheet:'M4 3h16v18H4z M4 9h16M4 15h16M10 9v12',
 image:'M3 4h18v16H3z M3 16l5-5 4 4 3-3 6 6 M16 8h.2',
 chat:'M4 4h16v13H9l-5 4z M8 9h8 M8 13h5',
 copy:'M9 9h11v12H9z M5 15H3V3h11v2',
 location:'M19 10c0 5-7 12-7 12S5 15 5 10a7 7 0 0 1 14 0 M14 10a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
 edit:'m4 15 12-12 5 5-12 12-6 1z M14 5l5 5',
 branch:'M6 4v12 M8 19a2 2 0 1 1-4 0 2 2 0 0 1 4 0 M20 5a2 2 0 1 1-4 0 2 2 0 0 1 4 0 M18 7q0 10-11 10',
 terminal:'m4 6 6 6-6 6 M12 18h8', layers:'m3 5 4 14 5-9 5 9 4-14',
 sun:'M12 2v20 M2 12h20 M5 5l14 14 M19 5 5 19 M8 3l8 18 M3 16l18-8',
 gem:'M12 2Q12 11 22 12Q12 13 12 22Q12 13 2 12Q12 11 12 2z',
 monitor:'M3 4h18v13H3zM8 21h8 M12 17v4', check:'m4 12 5 5L20 6',
};
const icon=k=>'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="'+(paths[k]||paths.doc)+'"/></svg>';
const bt=(act,label,ic='',cls='outline',arg='',attrs='')=>'<button class="'+cls+'" data-act="'+act+'" data-arg="'+esc(arg)+'" '+attrs+'>'+(ic?icon(ic):'')+esc(label)+'</button>';
const ib=(act,ic,label,arg='',cls='')=>bt(act,'',ic,'icon '+cls,arg,'title="'+esc(label)+'" aria-label="'+esc(label)+'"');
const palette=['#4169ee','#16b6a1','#f79a55','#9269e7','#e56fa4','#1488cb','#8b98af'];
const color=s=>palette[S.sources.indexOf(s)]||'hsl('+(Math.max(0,S.sources.indexOf(s))*137%360)+' 56% 46%)';
const style=c=>'style="--c:'+c+';--bg:color-mix(in srgb,'+c+' 9%,white)"';
const types={'代码':['code','#5364de'],'文档':['doc','#3884df'],'表格':['sheet','#109770'],'设计':['image','#9956d7'],'提示词':['gem','#a357c9'],'对话成果':['chat','#2084a4'],'工具包':['box','#d58032'],'方案':['doc','#cd7637'],'数据':['sheet','#198c8b'],'演示':['doc','#e57547'],'影音':['image','#ea6389']};
const type=k=>types[k]||types['文档'];
const ft=k=>'<span class="ft" '+style(type(k)[1])+'>'+icon(type(k)[0])+'</span>';
const src=s=>'<span class="src"><i '+style(color(s))+'>'+icon((['terminal','layers','sun','code','chat','gem','monitor'])[S.sources.indexOf(s)])+'</i>'+esc(s)+'</span>';
const value=a=>'<span class="value" '+style(({'提示词':'#8649c3','自动化':'#365ad1','实现参考':'#315abe','参考数据':'#0a856d','可复用':'#0c856c','决策依据':'#9656bf','可交付':'#b16b14','待评估':'#65708a'})[a.label]||'#526196')+' title="'+esc(a.note||a.reason)+'">'+esc(a.label)+'</span>';
const dateKey=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
const days=n=>Array.from({length:n},(_,i)=>{let d=new Date();d.setDate(d.getDate()+i+1-n);return dateKey(d)});
const shortDate=d=>d.slice(5,10).replace('-','/');
function when(d){
 const day=d.slice(0,10), [yesterday,today]=days(2);
 return (day===today?'今天':day===yesterday?'昨天':d.slice(0,4)===today.slice(0,4)?shortDate(d):day)+' '+d.slice(11,16)
}
const size=n=>n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KB':(n/1048576).toFixed(1)+' MB';
const unique=arr=>[...new Set(arr)];
const groups=(arr,key)=>{let m=new Map();for(let a of arr)m.set(a[key],(m.get(a[key])||0)+1);return [...m.entries()].sort((a,b)=>b[1]-a[1])};
const option=(v,label,selected)=>'<option value="'+esc(v)+'" '+(v===selected?'selected':'')+'>'+esc(label)+'</option>';
const sel=(id,arr,current,all='')=>'<select id="'+id+'" aria-label="'+esc(all||id)+'">'+(all?option('',all,current):'')+arr.map(k=>option(k,k,current)).join('')+'</select>';
const pages={home:'知识树',revisit:'朝花夕拾',talks:'全部对话',overview:'统计概览',library:'全部文件',time:'时间轴',star:'重要资产',roots:'采集来源',sync:'同步联动',devices:'多设备'};
const blank=()=>({q:'',kind:'',source:'',project:'',day:''});
let S,page='home',F=blank(),limit=60,range=14,current,tab='text',draft=[],dest=null,toastId,noticeId,autoWarned=false;
async function api(op,data={}){
 const res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-AssetDock':token},body:JSON.stringify({op,demo:S?.demo,...data})});
 const result=await res.json();
 if(!res.ok)throw new Error(result.error||'本机操作失败');
 return result
}
function note(s){
 const host=modal.open?modal:panel.open?panel:null;
 if(host){
  let msg=host.querySelector('.msg');if(msg){msg.textContent=s;clearTimeout(noticeId);noticeId=setTimeout(()=>msg.textContent='',4800);return}
 }
 const t=$('#toast');t.textContent=s;t.classList.add('visible');clearTimeout(toastId);toastId=setTimeout(()=>t.classList.remove('visible'),4000)
}
function shell(){
 const nav=(k,ic,n='')=>'<button class="nav '+(page===k&&!F.kind?'active':'')+'" data-act="nav" data-arg="'+k+'" title="'+pages[k]+'">'+icon(ic)+'<span>'+pages[k]+'</span><small>'+n+'</small></button>';
 side.innerHTML='<button class="brand" data-act="nav" data-arg="home"><img src="/logo.svg" alt=""><div><b>造物簿</b><small>AssetDock</small></div></button>'+
 '<div class="group">工作空间</div>'+nav('home','tree')+nav('revisit','flower',Math.min(S.revisit.prefs.count,S.revisit.cards.length)||'')+nav('talks','chat')+nav('library','stack',S.items.filter(a=>!a.thread).length)+nav('time','time')+nav('star','star',S.items.filter(a=>a.star).length)+nav('overview','home')+
 (S.items.some(a=>!a.thread)?'<div class="group">文件分类</div>'+groups(S.items.filter(a=>!a.thread),'bucket').map(([k,n])=>'<button data-act="kind" data-arg="'+esc(k)+'" class="nav type '+(F.kind===k?'active':'')+'" '+style(type(k)[1])+'>'+icon(type(k)[0])+'<span>'+esc(k)+'</span><small>'+n+'</small></button>').join(''):'')+
 '<div class="navbottom">'+nav('roots','input')+nav('devices','monitor')+nav('sync','sync',S.sync.enabled?'开':'')+'<div class="foot flex"><span class="dot" style="--c:'+(S.paused?'#a3aabd':'#27b386')+'"></span>'+(S.demo?'示例库 · 本机运行':S.paused?(S.scanning?'正在停止':'采集已停止'):S.scanning?'正在扫描本机':S.roots.length?'每分钟自动采集':'本机运行')+'</div></div>';
 topbar.innerHTML='<div class="flex grow">'+ib('collapse','menu',document.body.classList.contains('compact')?'展开侧栏':'收起侧栏')+'<label class="search">'+icon('search')+'<input type="search" id="q" placeholder="搜索方向、主题、文件或用途" value="'+esc(F.q)+'" autocomplete="off"><kbd>Ctrl K</kbd></label></div><div class="flex topActions">'+
 (S.demo?'<span class="badge">示例数据</span>'+bt('personal',S.configured?'返回个人库':'接入我的数据','add','primary'):
 bt('toggle',S.paused?'启动采集':'停止采集',S.paused?'play':'stop',S.paused?'primary':'outline')+
 (!S.paused?bt('scan',S.scanning?'采集中…':'立即扫描','sync','primary','',S.scanning?'disabled':''):''))+
 (host?'<i class="hostline"></i>'+ib('hide','hide','隐藏到托盘或菜单栏')+
 (window.chrome?.webview?'<div class="caption">'+ib('minimize','minus','最小化')+ib('maximize',window.maximized?'restore':'max',window.maximized?'还原窗口':'最大化')+ib('quit','close','关闭并退出','','exit')+'</div>':bt('quit','退出','power','hostbtn exit')):'')+'</div>';
 signal(S.demo?'demo':S.paused?'paused':'running')
}
function title(h,p,action=''){return '<div class="between title"><div><h1>'+esc(h)+'</h1><p>'+esc(p)+'</p></div>'+action+'</div>'}
function spark(dates,stamps,c,i){
 let data=dates.map(day=>stamps.filter(s=>s.slice(0,10)<=day).length);
 let low=Math.min(...data),high=Math.max(...data),ys=data.map(n=>high===low?17:27-24*(n-low)/(high-low));
 let path='M0 '+ys[0];for(let j=1;j<ys.length;j++){let x=j*100/(ys.length-1),m=x-50/(ys.length-1);path+=' C'+m+' '+ys[j-1]+' '+m+' '+ys[j]+' '+x+' '+ys[j]}
 return '<svg class="spark" viewBox="0 0 100 32" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="g'+i+'" x1="0" y1="0" x2="0" y2="1"><stop stop-color="'+c+'" stop-opacity=".17"/><stop offset="1" stop-color="'+c+'" stop-opacity=".01"/></linearGradient></defs><path d="'+path+' L100 32 H0 Z" fill="url(#g'+i+')"/><path d="'+path+'" stroke="'+c+'" fill="none" stroke-width="2" stroke-linecap="round"/></svg>'
}
function overview(){
 let a=S.items, all=a.flatMap(r=>r.versions), first=a.map(r=>r.versions.at(-1).at), stars=a.filter(r=>r.star), dates=days(range), sources=groups(a,'source');
 const overviewText=S.demo?'这里展示的是独立示例库中的虚构资料。':(S.last?'上次扫描 '+when(S.last.at)+' · 新增 '+S.last.count+' 个版本':'在这里回顾各个平台的产出。');
 let html=title('资产总览',overviewText+(!S.demo&&S.waiting.length?' · WorkBuddy 等待本机目录':'') ,'<div class="flex">'+bt('export','导出清单','download')+bt('review','资产回顾','doc','primary','7')+'</div>');
 if(!a.length)return html+empty();
 let stats=[['独立资产','stack',first,'home',palette[0]],['累计版本','branch',all.map(v=>v.at),'time',palette[3]],['重要资产','star',stars.map(r=>r.versions.at(-1).at),'star','#eea027'],['产出平台','layers',sources.map(([s])=>a.filter(r=>r.source===s).map(r=>r.versions.at(-1).at).sort()[0]),'sources',palette[1]]];
 html+='<div class="stats">'+stats.map(([label,ic,data,target,c],i)=>'<button class="stat card" style="--c:'+c+'" data-act="stat" data-arg="'+target+'" title="按首次记录时间累计 · '+label+'"><span class="meta">'+icon(ic)+label+'</span><strong>'+data.length+'</strong>'+spark(dates,data,c,i)+'</button>').join('')+'</div>';
 let sums=dates.map(d=>all.filter(v=>v.at.startsWith(d))),ceil=Math.max(4,Math.ceil(Math.max(...sums.map(day=>day.length))/4)*4);
 const bars=sums.map((day,i)=>'<button data-act="day" data-arg="'+dates[i]+'" class="column" title="'+dates[i]+' · '+day.length+' 个版本" aria-label="'+dates[i]+'，'+day.length+' 个版本">'+S.sources.map(s=>{
   let n=day.filter(v=>v.source===s).length;return n?'<em style="--c:'+color(s)+';height:'+100*n/ceil+'%"></em>':''
 }).join('')+'<span>'+(range===7||i%2===0||i===range-1?shortDate(dates[i]):'')+'</span></button>').join('');
 let p=0;
 const conic=sources.map(([s,n])=>{let start=p;p+=100*n/a.length;return color(s)+' '+start+'% '+Math.max(start,p-.65)+'%,white 0 '+p+'%'}).join(',');
 html+='<div class="insights"><section class="card"><div class="between"><h2>产出趋势 <small>· 版本数</small></h2><select class="small" id="range" aria-label="趋势范围">'+[7,14].map(n=>option(n,'近 '+n+' 天',range)).join('')+'</select></div><div class="plot"><div class="grid">'+[0,1,2,3,4].map(i=>'<div style="bottom:'+25*i+'%"><span>'+ceil*i/4+'</span></div>').join('')+'</div><div class="columns">'+bars+'</div></div></section>'+
 '<section class="card" id="sources"><div class="between"><h2>来源分布</h2><small>按独立资产</small></div><div class="donutrow"><div class="donut" style="background:conic-gradient('+conic+')"><div class="hole"><b>'+a.length+'</b><small>份资产</small></div></div><div class="legend">'+sources.map(([s,n])=>'<button data-act="source" data-arg="'+esc(s)+'"><span class="flex"><i class="dot" style="--c:'+color(s)+'"></i>'+esc(s)+'</span><b>'+n+'</b></button>').join('')+'</div></div></section></div>';
 let picks=S.picks.filter(p=>a.some(row=>row.id===p.id));
 if(picks.length){
  html+='<section class="card picks"><div class="between"><h2>值得复用</h2><small>本机盘点 · 点击查看原件</small></div><div class="picklist">'+picks.map(p=>'<button data-act="detail" data-arg="'+esc(p.id)+'"><div class="flex"><strong>'+esc(p.title)+'</strong>'+icon('right')+'</div><p>'+esc(p.why)+'</p><small>'+esc(p.context)+'</small></button>').join('')+'</div></section>';
 }
 return html+table(a.slice(0,8),true)
}
function filtered(){
 let q=F.q.trim().toLowerCase();
 return S.items.filter(a=>(page!=='star'||a.star)&&(page!=='library'||!a.thread)&&(page!=='talks'||a.thread)&&
  (page!=='home'||!mapView.filter||a.bucket===mapView.filter)&&(!F.kind||a.bucket===F.kind)&&(!F.source||a.source===F.source)&&(!F.project||a.project===F.project)&&
  (!F.day||a.versions.some(v=>v.at.startsWith(F.day)))&&(!q||[a.area,a.topic,a.step,a.purpose,a.title,a.kind,a.project,a.source,a.label,a.reason,a.note,a.path,a.thread].join(' ').toLowerCase().includes(q)))
}
function filters(){
 const values=(field)=>unique(S.items.filter(a=>page==='library'?!a.thread:page==='talks'?a.thread:true).map(a=>a[field])).sort();
 return '<div class="filters">'+(page==='talks'?'':sel('kind',values('bucket'),F.kind,'全部分类'))+sel('source',values('source'),F.source,'全部平台')+sel('project',values('project'),F.project,'全部项目')+(page==='time'?'<input aria-label="指定日期" type="date" class="input" id="day" value="'+esc(F.day)+'">':'')+(Object.values(F).some(Boolean)?bt('reset','重置筛选','close','plain'):'')+'</div>'
}
function empty(){
 let none=!S.items.length;
 return '<section class="card empty">'+icon(none?'input':page==='star'?'star':'search')+'<h2>'+(none?(S.scanning?'正在从本机采集产出':'开始整理你的第一份资产'):page==='star'&&!Object.values(F).some(Boolean)?'点击资产旁的星标，把重要成果留在这里':'没有符合条件的产出')+'</h2>'+
 (none?'<p>选择会话目录或添加一个项目文件夹，源文件保持不变。</p>'+bt('nav','选择采集来源','folder','primary','roots'):bt('nav','查看全部资产','arrow','outline','library'))+'</section>'
}
const more=n=>n>limit?'<div class="more">'+bt('more','再显示 '+Math.min(60,n-limit)+' 条','','plain')+'</div>':'';
function table(arr,recent=false){
 if(!arr.length)return empty();
 return '<section class="card table">'+(recent?'<div class="between tableHead"><h2>最近更新</h2><button class="plain" data-act="nav" data-arg="library">查看全部 '+icon('right')+'</button></div>':'')+
 '<div class="tr th"><span>资产名称</span><span class="src">来源</span><span class="value">价值标签</span><span class="ver">版本</span><span>更新时间</span><span></span></div>'+
 arr.slice(0,limit).map(a=>'<div class="tr" data-act="detail" data-arg="'+a.id+'"><div class="flex">'+ft(a.kind)+'<div class="grow"><button class="name" title="'+esc(a.title)+'">'+esc(a.title)+'</button><small class="cut">'+(a.missing?'原件缺失 · ':'')+esc(a.project)+' · '+esc(a.kind)+'</small></div></div>'+src(a.source)+value(a)+'<span class="ver">v'+a.current+'</span><span class="muted" title="'+esc(a.at)+'">'+when(a.at)+'</span>'+ib('star','star',a.star?'取消重要标记':'标为重要',a.id,a.star?'starred':'')+'</div>').join('')+more(arr.length)+'</section>'
}
function events(arr){
 return arr.flatMap(a=>a.versions.filter(v=>!F.day||v.at.startsWith(F.day)).map(v=>({a,v}))).sort((x,y)=>y.v.at.localeCompare(x.v.at))
}
function timeline(rows){
 if(!rows.length)return empty();
 let result='',day='';
 for(let {a,v} of rows.slice(0,limit)){
  if(day!==v.at.slice(0,10)){if(day)result+='</div></div>';day=v.at.slice(0,10);result+='<h3 class="day">'+day+'</h3><div class="eventline"><div class="card">'}
  result+='<div class="event" data-act="version" data-arg="'+a.id+':'+v.num+'"><time>'+v.at.slice(11,16)+'</time>'+ft(a.kind)+'<div class="grow"><button class="name cut" style="display:block;max-width:100%">'+esc(a.title)+'</button><small class="cut">'+esc(a.project)+' · '+(v.num===1?'首次记录':'版本更新')+'</small></div>'+src(v.source)+'<span class="ver">v'+v.num+'</span>'+icon('right')+'</div>'
 }
 return result+'</div></div>'+more(rows.length)
}
function render(full=true){
 if(full)shell();
 let body='';
 main.classList.toggle('isMap',page==='home');
 if(page==='home')body=treePage();
 else if(page==='overview')body=overview();
 else if(page==='devices')body=devicePage();
 else if(page==='revisit')body=flowerPage();
 else if(page==='talks'||page==='library'){
  const arr=filtered(),topics=topicGroups(arr).flatMap(d=>d.topics);
  body=title(page==='talks'?'全部对话':F.kind||pages[page],topics.length+' 个主题 · '+(page==='talks'?unique(arr.map(a=>a.thread)).length+' 个会话':arr.length+' 份文件'),page==='talks'?bt('review','导出主题回顾','doc','outline','0'):bt('export','导出清单','download'))+filters()+(page==='talks'?talkGroups(arr):fileGroups(arr))
 }
 else if(page==='roots')body=roots();
 else if(page==='sync')body=syncPage();
 else {
  let arr=filtered(),rows=page==='time'?events(arr):[];
  body=title(pages[page],page==='time'?rows.length+' 个版本 · 按产出时间倒序排列':arr.length+' 份资产 · '+unique(arr.map(a=>a.project)).length+' 个项目',bt('export','导出清单','download'))+filters()+(page==='time'?timeline(rows):table(arr))
 }
 main.innerHTML=(!S.demo&&(S.scanError||S.syncError||S.last?.failed)?'<div class="warning">'+esc([S.scanError,S.syncError,...(S.last?.errors||[])].filter(Boolean).join('\n'))+'</div>':'')+body
 mountMap();flowerRefresh()
}
function nav(k,filter={}){
 flowerDismiss();flowers.more=0;flowers.older=0;flowers.history=false;
 if(k==='home')resetMap();
 page=k;limit=60;F={...blank(),...filter};
 if(k==='roots')draft=S.roots.map(r=>({...r}));
 dest=null;render();window.scrollTo(0,0)
}
function box(host,h,content,foot=''){
 flowerDismiss();
 host.innerHTML='<div class="between modalHead"><h2>'+esc(h)+'</h2>'+ib('close','close','关闭')+'</div><div class="modalBody">'+content+'</div><div class="modalFoot">'+foot+'<div class="msg" role="status" style="width:100%"></div></div>';
 if(!host.open)host.showModal()
}
function dl(pairs){
 return '<dl>'+pairs.map(([label,text])=>'<dt>'+label+'</dt><dd>'+esc(text)+'</dd>').join('')+'</dl>'
}
async function detail(id,num,keep=false){
 const prev=keep?panel.querySelector('.modalBody')?.scrollTop:0;
 const a=current=await api('detail',{id,num}),v=a.version;
 if(!keep)tab='text';
 if(tab==='diff'&&a.diff===null)tab='text';
 const item=S.items.find(r=>r.id===id);
 const trace=dl([['来源',v.source+' · '+a.project],['时间依据',v.clock],['产出时间',v.at.replace('T',' ')],['收录时间',v.saved.replace('T',' ')],['原件位置',a.path],...(v.line?[['会话编号',a.thread],['消息位置','第 '+v.line+' 行']]:[]),['大小',size(v.size)],['SHA-256',v.checksum]]);
 const versionList=item.versions.map(t=>'<button class="version '+(v.num===t.num?'active':'')+'" data-act="version" data-arg="'+id+':'+t.num+'">v'+t.num+(t.num===a.current?' · 最新':'')+'<small>'+when(t.at)+'</small></button>').join('');
 const text=v.body===null?'此版本仅保留文件指纹和位置。二进制文件、非 UTF-8 文件及超过 256 KiB 的文件不存储文本快照。':v.body||'（空文件）';
 const tabs=[['text','内容预览'],...(a.diff!==null?[['diff','与上一版比较']]:[]),['trace','溯源信息']];
 let body='<section><div class="flex">'+ft(a.kind)+'<div class="grow"><h2>'+esc(a.title)+'</h2><div class="meta wrap">'+src(v.source)+' · '+esc(a.project)+' · '+esc(a.kind)+'</div></div>'+ib('star','star',a.star?'取消重要标记':'标为重要',id,a.star?'starred':'')+'</div></section>'+
 '<section><div class="between"><span class="muted">'+esc(item.area)+' / '+esc(item.topic)+'</span>'+bt('placeItem','调整归类','tree','plain',id)+'</div><div class="box"><div class="between"><div class="flex">'+value(a)+'<small>'+(a.note?'我的说明':'用途与价值')+'</small></div>'+bt('edit','编辑','edit','plain')+'</div><p>'+esc(item.purpose)+'</p></div></section>'+
 '<section><h3>版本记录 · '+a.current+'</h3><div class="versions">'+versionList+'</div></section>'+
 '<section><div class="tabs">'+tabs.map(([k,label])=>bt('tab',label,'','tab '+(tab===k?'active':''),k)).join('')+'</div><div class="muted">'+esc(v.clock)+' · '+v.at.slice(0,19).replace('T',' ')+' · '+size(v.size)+'</div>'+
 (tab==='trace'?trace:'<pre>'+esc(tab==='diff'?a.diff:text)+'</pre>')+'</section>'+
 '<section><h3>'+(v.line?'会话文件 · 第 '+v.line+' 行':'本机原件')+'</h3><div class="muted" style="overflow-wrap:anywhere">'+esc(a.path)+'</div><div class="flex wrap actions">'+bt('reveal','定位原件','location','outline','',a.exists?'':'disabled')+bt('copyPath','复制路径','copy')+'</div>'+
 (!a.exists?'<p class="muted">原件已移动或删除，历史索引仍可查阅。</p>':v.num!==a.current?'<p class="muted">定位会打开当前文件所在位置，历史快照只保存在索引中。</p>':'')+'</section>'+
 (a.siblings.length?'<section><h3>同目录的其他命名版本</h3><small>按文件名中的版本标记识别，各自保留原路径。</small>'+a.siblings.map(t=>bt('detail',t.title,'right','plain cut',t.id,'style="max-width:100%"')).join('')+'</section>':'')+
 (a.related.length?'<section><h3>关联产出 · 最新版</h3>'+a.related.map(t=>bt('detail',t.title,'right','plain cut',t.id,'style="max-width:100%"')).join('')+'</section>':'')+
 (a.sent?'<section><p class="box">已于 '+when(a.sent.at)+' 写入收件箱 · '+esc(a.sent.target)+'。最终状态请在 KnowledgeSync 查看。</p></section>':'');
 box(panel,'资产详情',body,bt('copy',v.body!==null?'复制内容':'复制摘要','copy')+bt('md','导出 Markdown','download')+
  (!S.demo?bt('preview',S.sync.enabled?'预览同步':'配置联动','sync','primary'):''));
 panel.querySelector('.modalBody').scrollTop=prev||0;
 const active=panel.querySelector('.version.active');if(active)active.parentElement.scrollLeft=active.offsetLeft-active.parentElement.offsetLeft
}
function roots(){
 const configured=p=>draft.some(r=>r.path===p);
 const suggested=S.suggestions.filter(s=>s.available&&!configured(s.path));
 return '<div class="settings">'+title('采集来源','只读取你选定的本机目录。窗口打开期间，每分钟检查一次变化。',bt(S.demo?'personal':'sample',S.demo?(S.configured?'返回个人库':'进入个人库'):'浏览示例库','stack'))+
 '<section class="card"><h2>在本机发现</h2><p>会话目录只提取助手的可见回答，跳过工具执行记录。支持 Codex、WorkBuddy、Claude Code 等 JSONL 记录。</p>'+
 (suggested.map(s=>'<div class="row between"><div class="grow"><h3>'+src(s.source)+' · '+(s.logs?'会话记录':'产出文件')+'</h3><div class="muted">'+esc(s.path)+'</div></div>'+bt('suggest','添加','add','outline',S.suggestions.indexOf(s))+'</div>').join('')||'<p class="actions">没有其他可自动识别的目录，可手动添加。</p>')+
  (!S.suggestions.some(s=>s.source==='WorkBuddy'&&s.available)?'<p class="actions">尚未发现 WorkBuddy 记录。可先接入默认目录，目录出现后会自动采集。</p>'+S.suggestions.map((s,i)=>s.source==='WorkBuddy'&&!configured(s.path)?bt('suggest',s.logs?'等待会话目录':'等待产出目录','add','plain',i):'').join(''):'')+'</section>'+
 '<section class="card"><div class="between wrap"><h2>我的目录 · '+draft.length+'</h2>'+bt('addRoot','添加目录','add')+'</div>'+
   draft.map((r,i)=>'<div class="row between"><div class="grow">'+src(r.source)+' · '+(r.logs?'会话 JSONL':'产出文件')+(S.waiting.includes(r.path)?' · 等待目录出现':'')+'<div class="muted">'+esc(r.path)+'</div></div>'+ib('removeRoot','close','停止采集此目录',i)+'</div>').join('')+
 '<p class="actions">目录会递归扫描。文本快照和索引以明文保存在本机，移除来源后保留历史。请避开敏感目录及同步目标，建议先选一个小项目。</p>'+
 '<div class="flex wrap actions">'+bt('saveRoots',draft.length?'保存并采集':'保存并停止采集','check','primary')+bt('undoRoots','撤销未保存的选择','','plain')+'</div></section>'+
 '<section class="card"><h2>本机索引</h2><p>'+esc(S.data)+'</p><p>'+(S.last?'上次采集 '+when(S.last.at)+' · 读取 '+S.last.opened+' 个文件 · 跳过 '+S.last.skipped+' 个离线文件':'暂未扫描个人资料')+'</p></section></div>'
}
function addRoot(){
 box(modal,'添加本机目录','<section><h3>采集类型与来源</h3><div class="flex wrap"><select id="mode"><option value="files">产出文件夹</option><option value="logs">会话记录 · JSONL</option></select><input class="input" id="provider" list="providers" maxlength="32" placeholder="选择或输入平台名称"><datalist id="providers">'+S.sources.map(s=>option(s,s,null)).join('')+'</datalist></div></section><section><h3>目录路径</h3><div class="flex"><input class="input pathbox" id="dir" placeholder="粘贴文件夹完整路径">'+bt('browse','选择','folder','outline','dir')+'</div><p class="muted actions">选产出文件夹时，所有文件都归为指定来源，留空归为本机文件。会话模式接受包含助手消息的 JSONL 文件。</p></section>',bt('close','取消')+bt('addConfirm','加入列表','add','primary'))
}
function syncPage(){
 const c=S.sync;
 if(S.demo)return '<div class="settings">'+title('同步联动','示例库与实际同步隔离。')+'<section class="card empty">'+icon('sync')+'<h2>KnowledgeSync</h2><p>切换到个人库后，可将重要内容交给 KnowledgeSync，再按现有路线写入 Obsidian 或飞书。</p>'+bt('personal',S.configured?'返回个人库':'接入我的数据','arrow','primary')+'</section></div>';
 return '<div class="settings">'+title('同步联动','通过本机收件箱单向交接，关闭联动后仍可独立使用造物簿。')+
 '<section class="card"><div class="between wrap"><h2>KnowledgeSync</h2><span class="pill">'+(c.enabled?'已开启 · '+esc(c.route):'已关闭')+'</span></div><p>已交接 '+S.sent+' 份记录。KnowledgeSync 会在下次计划或手动同步时处理，投递状态以它的执行记录为准。</p>'+
 (c.enabled?'<div class="actions">'+bt('off','关闭联动','close')+'</div><p>关闭后不再写入，已交给 KnowledgeSync 的文件会保留。</p>':'')+'</section>'+
 '<section class="card"><h2>连接数据目录</h2><p>选择 KnowledgeSync 含 config.json 和 inbox 的目录。目标与投递计划在 KnowledgeSync 内设置。</p>'+
 '<div class="flex actions"><input class="input pathbox" id="ksPath" value="'+esc(c.path)+'">'+bt('browse','选择','folder','outline','ksPath')+'</div><div class="actions">'+bt('detect','检测同步路线','sync')+'</div><div id="detected"></div></section>'+
 '<section class="card"><h2>交接范围</h2><p>默认手动预览，每份摘要包含标题、来源、项目、时间、版本和价值说明。可另选正文，不附加原始二进制文件。内容可能含有路径或隐私信息。</p><p class="actions">在 KnowledgeSync 2.5.1 中，Codex、ChatGPT、Gemini 使用对应来源。其他平台经 Markdown 导入，收件箱会归入 Gemini，真实来源保留在正文。</p></section></div>'
}
function route(){
 const c=S.sync;
 $('#detected').innerHTML='<div class="box actions">投递到 '+esc(dest.route)+(dest.paused?' · 计划已暂停':'')+(dest.exchange?' · 已开启多设备同步':'')+'</div><label class="check"><input id="content" type="checkbox" '+(c.content?'checked':'')+'>附加文本内容（最多 32,000 字）</label><br><label class="check"><input id="auto" type="checkbox" '+(c.auto?'checked':'')+'>自动发送全部已星标资产及后续新版本</label><p>启用自动发送后会立即交接现有星标，新增星标、更新说明和版本变化也可能写入收件箱。取消星标无法撤回。</p><div class="actions">'+bt('enable','确认联动设置','check','primary')+'</div>'
}
function saveFile(filename,text,type='text/plain'){
 const url=URL.createObjectURL(new Blob([text],{type:type+';charset=utf-8'})),a=document.createElement('a');
 a.href=url;a.download=filename.replace(/[<>:"/\\|?*]/g,'_');a.click();setTimeout(()=>URL.revokeObjectURL(url),20000)
}
function exportList(fmt){
 const data=events(filtered()).map(({a,v})=>({title:a.title,source:v.source,project:a.project,kind:a.kind,version:v.num,at:v.at,important:!!a.star,value:a.label,reason:a.note||a.reason,path:a.path,thread:a.thread,id:a.id}));
 if(!data.length)return note('没有可导出的记录');
 const name='造物簿-'+dateKey(new Date());
 if(fmt==='json')saveFile(name+'.json',JSON.stringify(data,null,2),'application/json');
 else{
  const csv=s=>{let raw=String(s);return '"'+(/^\s*[=@+\-]/.test(raw)?"'":'')+raw.replaceAll('"','""')+'"'};
  saveFile(name+'.csv','\uFEFF标题,来源,项目,分类,版本,时间,重要,价值标签,说明,路径,会话,资产编号\r\n'+data.map(r=>Object.values(r).map(csv).join(',')).join('\r\n'),'text/csv')
 }
 modal.close()
}
function review(period){
 const from=period?days(period)[0]:'',until=dateKey(new Date());
 const items=(page==='talks'||page==='home'?filtered():S.items).map(a=>({...a,vs:a.versions.filter(v=>!period||(v.at.slice(0,10)>=from&&v.at.slice(0,10)<=until))})).filter(a=>a.vs.length);
 const versions=items.flatMap(a=>a.vs),stars=items.filter(a=>a.star);
 const title=(S.demo?'示例 · ':'')+'跨平台资产回顾 · '+(period?from+' 至 '+until:'全部时间');
 const summary=[items.length+' 份资产，'+versions.length+' 个版本，涉及 '+unique(items.map(a=>a.project)).length+' 个项目。其中 '+items.filter(a=>a.vs.some(v=>v.num===1)).length+' 份首次记录，'+stars.length+' 份已标星。'];
 if(items.length){
  for(const d of topicGroups(items)){
   summary.push('','## '+d.name);
   for(const t of d.topics)summary.push('- '+t.name+' · '+storyLine(t.rows)+'\n  '+topicIntro(t))
  }
  summary.push('','## 各平台产出');
  for(const [s,n] of groups(versions,'source')){
   const list=items.filter(a=>a.vs.some(v=>v.source===s));
   summary.push('- '+s+' · '+list.length+' 份资产 / '+n+' 个版本。'+groups(list,'kind').map(([t,c])=>t+' '+c).join('，')+'。')
  }
  const revisited=items.filter(a=>a.vs.length>1).sort((a,b)=>b.vs.length-a.vs.length);
  if(revisited.length)summary.push('','## 反复打磨的成果',...revisited.slice(0,5).map(a=>'- '+a.title+' · '+a.project+' · 本期记录 '+a.vs.length+' 版'));
  const highlights=stars.length?stars.filter(a=>!a.thread):items.filter(a=>!a.thread&&a.label!=='待评估').slice(0,5);
  if(highlights.length)summary.push('',stars.length?'## 标星成果与价值':'## 值得回看的成果（规则推荐）',...highlights.map(a=>'- '+a.title+'（'+a.source+'）\n  '+(a.note||a.reason)));
  const lost=items.filter(a=>a.missing);
  if(lost.length)summary.push('','## 需要检查的原件',...lost.map(a=>'- '+a.title+' · 原路径不可用'));
 }else summary.push('当前时间段没有产出，可切换为全部时间。');
 box(modal,'资产回顾','<div class="flex">'+[7,30,0].map(n=>bt('review',n?'近 '+n+' 天':'全部时间','',period===n?'primary':'outline',n)).join('')+'</div><div class="report" id="report">'+esc('# '+title+'\n\n'+summary.join('\n'))+'</div>',bt('reportCopy','复制回顾','copy')+bt('reportSave','导出 Markdown','download','primary'))
}
async function mark(a,star,noteText){
 if(!S.demo&&S.sync.enabled&&S.sync.auto&&star&&!autoWarned){
  if(!confirm('已启用自动同步。标星或更新说明会把当前版本交给 KnowledgeSync，确认继续？'))return;
  autoWarned=true
 }
 S=await api('mark',{id:a.id,star,note:noteText});render();
 if(modal.open)modal.close();if(panel.open){if(current?.id===a.id)await detail(a.id,current.version.num,true);else await detail(a.id)}
 note(S.syncError||(!S.demo&&S.sync.auto&&star?'已保存并交给 KnowledgeSync':'已保存'))
}
async function act(k,x,b){
 const a=current, ref=a&&{id:a.id,num:a.version.num};
 switch(k){
 case 'collapse':collapse(!document.body.classList.contains('compact'));localStorage.setItem('side',document.body.classList.contains('compact')?'1':'0');signal(document.body.classList.contains('compact')?'collapsed':'expanded');return shell();
 case 'hide':case 'quit':case 'minimize':case 'maximize':return signal(k);
 case 'toggle':return toggleWork();
 case 'nav':return nav(x);
 case 'personal':if(!S.configured&&page!=='roots')return nav('roots');S=await api('mode',{sample:false});return nav('home');
 case 'sample':S=await api('mode',{sample:true});return nav('home');
 case 'kind':return nav('library',{kind:x});
 case 'source':return nav('library',{source:x});
 case 'day':return nav('time',{day:x});
 case 'stat':return x==='sources'?$('#sources').scrollIntoView({behavior:'smooth',block:'center'}):nav(x);
 case 'more':limit+=60;return render(false);
 case 'reset':return nav(page);
 case 'scan':if(!S.roots.length)return nav('roots');S=await api('scan');render();return note('正在检查目录变化');
 case 'close':return b.closest('dialog').close();
 case 'detail':return detail(x);
 case 'version':{const [id,n]=x.split(':');return detail(id,Number(n),panel.open)}
 case 'tab':tab=x;return detail(a.id,a.version.num,true);
 case 'star':{const row=S.items.find(t=>t.id===x);return mark(row,!row.star,row.note)}
 case 'edit':return box(modal,'编辑价值说明','<p class="muted">说明适用于整份资产。清空可恢复本机规则生成的说明。</p><textarea id="note" rows="5" maxlength="500" placeholder="'+esc(a.reason)+'">'+esc(a.note)+'</textarea><label class="check"><input id="important" type="checkbox" '+(a.star?'checked':'')+'>标为重要资产</label>',bt('close','取消')+bt('saveNote','保存','check','primary'));
 case 'saveNote':return mark(a,$('#important').checked,$('#note').value);
 case 'copy':case 'copyPath':await navigator.clipboard.writeText(k==='copyPath'?a.path:a.version.body??a.markdown);return note('已复制');
 case 'reveal':await api('reveal',ref);return;
 case 'md':return saveFile(a.title.slice(0,90)+'-v'+a.version.num+'.md',a.markdown,'text/markdown');
 case 'export':return box(modal,'导出资产清单','<p>导出当前筛选下的 '+filtered().length+' 份资产，共 '+events(filtered()).length+' 条版本记录。包含本机路径和价值说明，不含原件及正文。分享前请检查私人信息。</p>',bt('list','JSON','download','outline','json')+bt('list','CSV 表格','download','primary','csv'));
 case 'list':return exportList(x);
 case 'review':return review(Number(x));
 case 'reportCopy':await navigator.clipboard.writeText($('#report').textContent);return note('已复制回顾');
 case 'reportSave':return saveFile('资产回顾-'+dateKey(new Date())+'.md',$('#report').textContent,'text/markdown');
 case 'suggest':{let {source,logs,path}=S.suggestions[Number(x)];draft.push({source,logs,path});render(false);return note('已加入列表，保存后开始采集')}
 case 'removeRoot':draft.splice(Number(x),1);return render(false);
 case 'undoRoots':return nav('roots');
 case 'addRoot':return addRoot();
 case 'browse':{let path=await api('browse');if(path&&$('#'+x))$('#'+x).value=path;return}
 case 'addConfirm':{let path=$('#dir').value.trim();if(!path)return note('请填写目录');draft.push({path,source:$('#provider').value.trim()||'本机文件',logs:$('#mode').value==='logs'});modal.close();render(false);return note('已加入列表，保存后开始采集')}
 case 'saveRoots':S=await api('roots',{roots:draft});nav('home');return note('已保存采集目录');
 case 'detect':dest=await api('inspect',{path:$('#ksPath').value});return route();
 case 'off':S=await api('sync',{opts:{enabled:false}});nav('sync');return note('已关闭自动和手动交接');
 case 'enable':{
  let auto=$('#auto').checked,content=$('#content').checked;
  if(dest.path.toLowerCase()!==$('#ksPath').value.toLowerCase()){note('请重新检测目标目录');return}
  if(!confirm('交接目标为 '+dest.route+(dest.exchange?'，并已启用多设备同步':'')+'。'+(auto?'将立即交接 '+S.items.filter(t=>t.star&&!t.missing).length+' 份星标资产以及后续更新。':'每次由你确认发送。')+(content?'包含文本正文。':'只发送摘要。')+'确认启用？'))return;
  S=await api('sync',{opts:{...dest,enabled:true,auto,content}});nav('sync');return note(S.syncError||'已更新同步设置')
 }
 case 'preview':{
  if(!S.sync.enabled){panel.close();return nav('sync')}
  let p=await api('preview',ref);
  return box(modal,'确认交接到 '+p.dest.route,'<p class="warning">请核对下方内容。写入后由 KnowledgeSync 按当前路线投递，可能发送到云端。'+(p.native?'':'此来源按通用 Markdown 导入，将归在 Gemini 下。')+'</p><pre>'+esc(p.text)+'</pre>',bt('close','取消')+bt('send','写入收件箱','sync','primary',p.key))
 }
 case 'send':{let msg=await api('send',{...ref,key:x});modal.close();S=await api('state');await detail(ref.id,ref.num,true);return note(msg)}
 default:return k.startsWith('flower')?flowerAction(k,x):k.startsWith('peer')?deviceAction(k,x):mapAction(k,x)
 }
}
document.addEventListener('click',e=>{
 if(e.target.tagName==='DIALOG'){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close();return}
 let b=e.target.closest('[data-act]');if(!b||b.disabled)return;
 act(b.dataset.act,b.dataset.arg,b).catch(err=>note(err.message))
});
document.addEventListener('input',e=>{
 if(e.target.id==='q'){
  flowerDismiss();F.q=e.target.value;limit=60;
  if(!['home','talks','library','time','star'].includes(page)){page='home';resetMap();side.querySelectorAll('.active').forEach(b=>b.classList.remove('active'));side.querySelector('.nav[data-arg="home"]').classList.add('active')}
  if(page==='home')mapView.fit=true;
  render(false)
 }
 if(e.target.id==='ksPath')$('#detected').innerHTML=''
});
document.addEventListener('change',e=>{
 const {id,value}=e.target;if(['kind','project','source','day'].includes(id)){F[id]=value;limit=60;render()}
 else if(id==='range'){range=Number(value);render(false)}
});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&!panel.open&&!modal.open){e.preventDefault();$('#q').focus()}});
async function boot(){
 try{
  collapse(localStorage.getItem('side')==='1');
  S=await api('state');render();
  setInterval(async()=>{
   try{
    const status=await api('ping');
    if(status.change===S.change&&status.scanning===S.scanning&&status.date===S.revisit.date){if(flowers.pending)flowerRefresh();return}
    if(modal.open||panel.open||document.activeElement?.id==='q')return;
    let before=S;S=await api('state');
    if(status.demo!==before.demo)return nav('home');
    if(!['roots','sync','devices'].includes(page))render();else shell()
   }catch{note('本机服务已停止，请重新启动造物簿')}
  },3000)
 }catch(e){main.textContent=e.message+' · 请退出后重新打开造物簿。'}
}
async function toggleWork(){
 if(!S||S.demo)return;
 if(!S.roots.length)return nav('roots');
 S=await api('toggle');if(['roots','sync'].includes(page))shell();else render();
 note(S.paused?'已停止采集和自动交接，可继续浏览已有资产':'已启动自动采集')
}
window.desktopAction=cmd=>{
 if(cmd==='reopen')return flowerOpen();
 if(cmd==='maximized'||cmd==='normal'){window.maximized=cmd==='maximized';if(S)shell()}
 if(cmd==='toggle')toggleWork().catch(err=>note(err.message));
 if(cmd==='compact'||cmd==='full'){collapse(cmd==='compact');shell()}
};
boot();
