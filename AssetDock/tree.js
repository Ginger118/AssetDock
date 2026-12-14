'use strict';
// A topic owns the conversation trail and all of its deliverables. Replies are evidence at the leaves.
const mapView={level:3,scale:1,x:0,y:0,fit:true,open:new Map(),nodes:[],drag:null,filter:'',story:null};
const branchColors=['#375de4','#079986','#9752d7','#d27838','#2383bc','#bd5687'];
const branchIcons=['code','folder','gem','sheet','chat','doc'];
const rankOf=(k)=>({'软件开发':0,'系统与工具':1,'内容创作':2,'数据分析':3,'产品设计':4,'人工智能':5}[k]??6);
const byTime=(a,b)=>a.at.localeCompare(b.at);
function splitBy(items,field){
 const map=new Map();
 for(let a of items){
  const k=a[field];
  if(!map.has(k))map.set(k,[]);
  map.get(k).push(a)
 }
 return [...map]
}
function topicGroups(items){
 const by=splitBy([...items].sort((a,b)=>byTime(b,a)),'area');
 return by.sort(([a],[b])=>rankOf(a)-rankOf(b)).map(([name,rows],i)=>({
  name,rows,c:branchColors[i%branchColors.length],
  topics:splitBy(rows,'topic').map(([topic,items])=>({name:topic,area:name,rows:items,c:branchColors[i%branchColors.length]}))
 }))
}
function stages(rows){
 const ordered=[...rows].sort(byTime);
 return splitBy(ordered,'step').map(([title,items])=>({title,items,first:items[0].at,last:items.at(-1).at}))
}
function storyLine(rows){
 const chat=rows.filter(a=>a.thread);
 const path=stages(chat.length?chat:rows).map(g=>g.title);
 return path.join(' → ')
}
function topicIntro(t){
 const steps=stages(t.rows.filter(a=>a.thread));
 const hints={'选题与排期':'把零散的想法变成可发布的选题，留下筛选方法和每周排期。','访谈设计':'从具体经历中提炼问题，把访谈发现留给下一轮选题。','造物簿':'把分散的 AI 产出收进个人库，沿主题回看文件和版本。','KnowledgeSync':'把对话送到笔记库，检查不同设备上的同步和交付。','Windows 存储与迁移':'弄清程序、工作区和产出各存在哪里，验证迁移范围。'};
 if(Object.hasOwn(hints,t.name))return hints[t.name];
 const memo=t.rows.find(a=>a.note)?.note;
 if(memo)return memo.slice(0,120);
 if(steps.length>1)return '从「'+steps[0].title+'」开始，逐步推进到「'+steps.at(-1).title+'」。';
 const tags=unique(t.rows.map(a=>a.label)).filter(t=>!['普通问答','待评估'].includes(t));
 return tags.length?'围绕「'+t.name+'」积累了'+tags.slice(0,3).join('、')+'方面的材料。':'正在探索「'+t.name+'」，展开下方记录可以回看最初的思路。'
}
function orderedBuckets(rows){
 const order=['对话','代码','文档','工具包'];
 const rank=k=>order.includes(k)?order.indexOf(k):order.length;
 return splitBy(rows,'bucket').sort(([a],[b])=>rank(a)-rank(b))
}
function mapModel(items){
 const dirs=topicGroups(items),m=mapView;
 m.nodes=[];
 function node(parent,label,info,rows,ic,color,shape){
  const depth=parent?parent.depth+1:0;
  const key=parent?parent.key+'/'+encodeURIComponent(shape==='leaf'?rows[0].id:label):'root';
  const n={key,label,info,rows,ic,color,shape,depth,parent,children:[],index:m.nodes.length,
    width:({root:193,area:174,topic:229,bucket:148,step:192,leaf:290})[shape],
    height:({root:82,area:72,topic:94,bucket:44,step:58,leaf:72})[shape]};
  if(parent)parent.children.push(n);m.nodes.push(n);
  return n
 }
 const root=node(null,'我的探索',dirs.length+' 个方向 · '+dirs.reduce((v,a)=>v+a.topics.length,0)+' 个主题',items,'tree','#3159ed','root');
 for(const [i,dir] of dirs.entries()){
  const area=node(root,dir.name,dir.topics.length+' 个主题',dir.rows,branchIcons[i%6],dir.c,'area');
  for(const t of dir.topics){
   const chat=t.rows.filter(a=>a.thread), trail=stages(chat.length?chat:t.rows);
   const strand=trail.length>1?trail[0].title+' → '+trail.at(-1).title:trail[0].title;
   const topic=node(area,t.name,strand,t.rows,'folder',dir.c,'topic');
   for(const [kind,rows] of orderedBuckets(t.rows)){
    const isChat=kind==='对话';
    const group=node(topic,isChat?'探索过程':kind,rows.length,rows,isChat?'branch':type(kind)[0],dir.c,'bucket');
    function leaf(child,a){
     const sub=a.thread?when(a.at)+' · '+a.source:a.purpose;
     node(child,a.title,sub,[a],a.thread?'chat':type(a.kind)[0],dir.c,'leaf')
    }
    if(isChat)for(const g of stages(rows)){
     const stage=node(group,g.title,shortDate(g.first)+' · '+g.items.length+' 条记录',g.items,'time',dir.c,'step');
     for(const a of g.items)leaf(stage,a)
    }else for(const a of rows)leaf(group,a)
   }
  }
 }
 m.root=root;
}
function treePage(){
 const m=mapView,items=filtered();
 const dirs=topicGroups(items);
 const n=dirs.reduce((acc,d)=>acc+d.topics.length,0);
 const tabs=[['','全部'],['对话','对话'],['代码','代码'],['文档','文档'],['工具包','工具包']];
 if(!S.items.length)return title('知识树','接入来源后，项目和成果会沿时间长成分支。')+empty();
 return '<div class="between mapHeading"><div><h1>知识树</h1><p>'+dirs.length+' 个研究方向 <span> / </span> '+n+' 个主题 <span> / </span> '+items.filter(a=>!a.thread).length+' 份文件</p></div><div class="flex">'+bt('review','探索回顾','doc','outline','0')+bt('nav','全部对话','chat','primary','talks')+'</div></div>'+
 '<section class="mapFrame"><div class="between tools"><div class="segments">'+tabs.map(([val,k])=>bt('mapFilter',k,'',m.filter===val?'on':'',val)).join('')+'</div><div class="flex">'+bt('depth','收起','shrink','mapBtn','1')+bt('depth','展开全部','expand','mapBtn','6')+'</div></div>'+
 (items.length?'<div id="canvas" tabindex="0" aria-label="知识树，拖拽平移，滚轮缩放。选择主题查看探索过程"><div id="world"></div></div>':empty())+
 '<div class="mapFoot"><div class="zoom">'+ib('zoom','minus','缩小','-1')+bt('actual','100%','','','', 'id="scale" title="原始比例"')+ib('zoom','add','放大','1')+'<i></i>'+ib('fit','focus','适应画布')+'</div><div class="mapHelp">拖动平移 · 滚轮缩放 · 点击分支查看内容</div><div id="mini" title="点击缩略图跳转"></div></div></section>'
}
function layoutMap(){
 const m=mapView;
 const edges=[],visible=[];
 let y=0;
 function visit(n,x){
  visible.push(n);
  n.x=x;
  n.open=n.children.length>0&&(m.open.has(n.key)?m.open.get(n.key):n.depth<m.level);
  let start=y;
  if(n.open){
   for(const child of n.children){
    visit(child,x+n.width+(n.depth===0?66:n.depth===1?62:54));
    edges.push([n,child])
   }
   n.y=(n.children[0].y+n.children.at(-1).y)/2;
   if(n.children.length===1&&n.height>n.children[0].height){
    const gap=Math.max(0,start+n.height/2-n.y);
    if(gap){
     function shift(a){a.y+=gap;if(a.open)a.children.forEach(shift)}
     shift(n);
    }
   }
   y=Math.max(y,n.y+n.height/2+16);
  }else {n.y=y+n.height/2;y+=n.height+11}
  if(n.shape==='topic')y+=16;
  if(n.shape==='area')y+=14;
 }
 visit(m.root,0);
 m.w=visible.reduce((w,n)=>Math.max(w,n.x+n.width+16),0);
 m.h=visible.reduce((h,n)=>Math.max(h,n.y+n.height/2+2),0);
 m.visible=visible;
 const path=([a,b])=>{
  const x=a.x+a.width,y=a.y,x2=b.x,mid=x+(x2-x)*.52;
  return '<path d="M'+x+' '+y+' C'+mid+' '+y+' '+mid+' '+b.y+' '+x2+' '+b.y+'" stroke="'+b.color+'" opacity="'+(b.depth<3?.68:.43)+'" stroke-width="'+(b.depth===1?2.7:1.9)+'" fill="none"/>'
 };
 m.lines=edges.map(path).join('');
}
function nodeCard(n){
 const branch=n.children.length>0, toggle=n.open?'收起':'展开';
 const meta=n.shape==='topic'?'<small>'+esc(n.info)+'</small><span class="nodeMeta">'+
  unique(n.rows.filter(a=>a.thread).map(a=>a.thread)).length+' 个会话 · '+n.rows.filter(a=>!a.thread).length+' 份文件</span>':
  n.shape==='bucket'?'<b>'+n.info+'</b>':'<small>'+esc(n.info)+'</small>';
 return '<div class="kn '+n.shape+'" data-n="'+n.index+'" style="--hue:'+n.color+';left:'+n.x+'px;top:'+(n.y-n.height/2)+'px;width:'+n.width+'px;height:'+n.height+'px">'+
 '<button class="nodeBody" data-act="inspectNode" data-arg="'+n.index+'" title="'+esc(n.label+' · '+n.info)+'"><i>'+icon(n.ic)+'</i><span><strong>'+esc(n.label)+'</strong>'+meta+'</span></button>'+
 (branch?'<button class="kToggle" title="'+esc(toggle+n.label)+'" aria-expanded="'+n.open+'" aria-label="'+esc(toggle+n.label)+'" data-act="openNode" data-arg="'+n.index+'">'+icon(n.open?'minus':'add')+'</button>':'')+'</div>'
}
function drawMap(){
 const m=mapView,world=$('#world');
 if(!world)return;
 layoutMap();
 world.style.width=m.w+'px';world.style.height=m.h+'px';
 world.innerHTML='<svg width="'+m.w+'" height="'+m.h+'" class="wires" aria-hidden="true">'+m.lines+'</svg>'+m.visible.map(nodeCard).join('');
 $('#mini').innerHTML='<svg width="116" height="57" viewBox="0 0 '+m.w+' '+m.h+'" preserveAspectRatio="none">'+m.lines+
 m.visible.map(n=>'<rect x="'+n.x+'" y="'+(n.y-n.height/2)+'" width="'+n.width+'" height="'+n.height+'" rx="12" fill="'+n.color+'" opacity=".5"/>').join('')+
 '<rect id="viewRect" stroke="#3159ed" stroke-width="1.2" vector-effect="non-scaling-stroke" fill="#3159ed13"/></svg>';
 transformMap()
}
function transformMap(){
 const m=mapView,c=$('#canvas');if(!c)return;
 const {clientWidth:w,clientHeight:h}=c;
 if(m.fit){m.scale=Math.max(.04,Math.min(1.15,(w-88)/m.w,(h-58)/m.h));m.x=(w-m.w*m.scale)/2;m.y=(h-m.h*m.scale)/2}
 const s=m.scale;
 m.x=Math.min(w-40,Math.max(36-m.w*s,m.x));m.y=Math.min(h-30,Math.max(30-m.h*s,m.y));
 $('#world').style.transform='translate('+m.x+'px,'+m.y+'px) scale('+s+')';
 $('#scale').textContent=Math.round(s*100)+'%';
 const v=$('#viewRect');
 for(let [k,n] of Object.entries({x:-m.x/s,y:-m.y/s,width:w/s,height:h/s}))v.setAttribute(k,n)
}
function zoomMap(target,cx,cy){
 const m=mapView,c=$('#canvas');if(!c)return;
 const x=cx??c.clientWidth/2,y=cy??c.clientHeight/2;
 const anchor=m.visible.reduce((a,b)=>Math.hypot(m.x+b.x*m.scale-x,m.y+b.y*m.scale-y)<Math.hypot(m.x+a.x*m.scale-x,m.y+a.y*m.scale-y)?b:a);
 const scale=Math.max(.04,Math.min(2.5,target)),old=m.scale;
 const ux=(x-m.x)/old-anchor.x,uy=(y-m.y)/old-anchor.y;
 m.fit=false;m.scale=scale;
 if(old<1.35&&scale>=1.35&&m.level<4){m.level=4;m.open.clear();drawMap()}
 if(old<1.75&&scale>=1.75&&m.level<6){m.level=6;m.open.clear();drawMap()}
 if(old>=.8&&scale<.8&&m.level>3){m.level=3;m.open.clear();drawMap()}
 m.x=x-(anchor.x+ux)*scale;m.y=y-(anchor.y+uy)*scale;
 transformMap()
}
let canvasObserver;
function mountMap(){
 if(canvasObserver)canvasObserver.disconnect();
 const c=$('#canvas'),m=mapView;
 if(!c)return;
 mapModel(filtered());drawMap();
 canvasObserver=new ResizeObserver(transformMap);canvasObserver.observe(c);
 c.onwheel=e=>{e.preventDefault();const r=c.getBoundingClientRect();zoomMap(m.scale*Math.exp(-Math.sign(e.deltaY)*.14),e.clientX-r.left,e.clientY-r.top)};
 c.onpointerdown=e=>{if(e.target.closest('button'))return;c.setPointerCapture(e.pointerId);m.drag={x:e.clientX-m.x,y:e.clientY-m.y};c.classList.add('moving')};
 c.onpointermove=e=>{if(!m.drag)return;m.fit=false;m.x=e.clientX-m.drag.x;m.y=e.clientY-m.drag.y;transformMap()};
 c.onlostpointercapture=c.onpointercancel=c.onpointerup=()=>{m.drag=null;c.classList.remove('moving')};
 c.onkeydown=e=>{if(e.key==='+'||e.key==='=')zoomMap(m.scale*1.2);if(e.key==='-')zoomMap(m.scale/1.2)};
 $('#mini').onclick=e=>{const b=$('#mini svg').getBoundingClientRect();m.fit=false;
  m.x=c.clientWidth/2-(e.clientX-b.left)/b.width*m.w*m.scale;m.y=c.clientHeight/2-(e.clientY-b.top)/b.height*m.h*m.scale;transformMap()}
}
function resetMap(){
 Object.assign(mapView,{fit:true,level:3,filter:'',drag:null,story:null});mapView.open.clear()
}
function bucketFiles(rows){
 return rows.map(a=>'<article class="fileRow"><div class="flex">'+ft(a.bucket)+'<div class="grow"><button class="name cut" data-act="detail" data-arg="'+a.id+'">'+esc(a.title)+'</button><small>'+esc(a.source)+' · '+when(a.at)+' · v'+a.current+'</small></div>'+ib('star','star',a.star?'取消标星':'标为重要',a.id,a.star?'starred':'')+'</div><p>'+esc(a.purpose)+'</p><div class="pathline"><code>'+esc(a.path)+'</code>'+ib('pathOf','copy','复制完整路径',a.id)+ib('locate','location','定位原件',a.id)+'</div></article>').join('')
}
function pathSteps(rows,expanded){
 const trail=stages(rows);
 return '<div class="steps">'+trail.map((g,i)=>'<details '+(expanded?'open':'')+'><summary><i>'+(i+1)+'</i><span>'+esc(g.title)+'</span><small>'+esc(g.first.slice(0,10))+' · '+g.items.length+' 条</small>'+icon('right')+'</summary>'+
 g.items.map(a=>'<button class="evidence" data-act="detail" data-arg="'+a.id+'"><small>'+when(a.at)+' · '+esc(a.source)+'</small><span>'+esc(a.title)+'</span>'+icon('right')+'</button>').join('')+'</details>').join('')+'</div>'
}
function talkGroups(rows){
 const dirs=topicGroups(rows);
 if(!dirs.length)return empty();
 return dirs.map(dir=>'<section class="areaList"><h2><i style="background:'+dir.c+'"></i>'+esc(dir.name)+'<small>'+dir.topics.length+' 个主题</small></h2>'+
  dir.topics.map(t=>'<article class="card threadGroup"><div class="between"><div><h2>'+esc(t.name)+'</h2><small>'+unique(t.rows.map(a=>a.thread)).length+' 个会话 · '+esc(unique(t.rows.map(a=>a.source)).join(' / '))+' · 更新于 '+when(t.rows[0].at)+'</small></div>'+bt('topic','查看分支','tree','plain',t.rows[0].id)+'</div><p>'+esc(topicIntro(t))+'</p>'+
  '<div class="stepChips">'+stages(t.rows).map(g=>'<span>'+esc(g.title)+'</span>').join(icon('arrow'))+'</div><details class="traceList"><summary>回看探索过程</summary>'+pathSteps(t.rows,false)+'</details></article>').join('')+'</section>').join('')
}
function fileGroups(rows){
 if(!rows.length)return empty();
 return topicGroups(rows).map(dir=>'<section class="areaList"><h2><i style="background:'+dir.c+'"></i>'+esc(dir.name)+'<small>'+dir.topics.length+' 个主题</small></h2>'+
  dir.topics.map(t=>'<article class="card threadGroup"><div class="between"><h2>'+esc(t.name)+'</h2>'+bt('topic','查看分支','tree','plain',t.rows[0].id)+'</div>'+
   orderedBuckets(t.rows).map(([k,all])=>'<details class="filegroup" open><summary>'+icon(type(k)[0])+esc(k)+' · '+all.length+icon('right')+'</summary>'+bucketFiles(all)+'</details>').join('')+'</article>').join('')+'</section>').join('')
}
function showBranch(n){
 if(n.shape==='leaf')return detail(n.rows[0].id);
 if(n.shape==='root'){mapView.fit=true;mapView.level=3;mapView.open.clear();return drawMap()}
 mapView.story=n;
 const rows=n.rows,chat=rows.filter(a=>a.thread),files=rows.filter(a=>!a.thread);
 const groups=orderedBuckets(files);
 const narrative=topicGroups(rows).flatMap(d=>d.topics);
 let content='<section><div class="meta">'+esc(unique(rows.map(a=>a.area)).join(' / '))+'</div><h2>'+esc(n.label)+'</h2><p class="muted">'+unique(chat.map(a=>a.thread)).length+' 个会话 · '+files.length+' 份文件</p></section>';
 if(narrative.length===1)content+='<section class="box"><p>'+esc(topicIntro(narrative[0]))+'</p></section>';
 if(chat.length)content+='<section><h3>探索过程</h3>'+narrative.map(t=>{
  const chats=t.rows.filter(a=>a.thread);return !chats.length?'':(narrative.length>1?'<h3>'+esc(t.name)+'</h3>':'')+pathSteps(chats,n.shape==='step')
 }).join('')+'</section>';
 if(files.length)content+='<section>'+groups.map(([kind,all])=>'<details class="filegroup" open><summary>'+icon(type(kind)[0])+esc(kind)+' · '+all.length+icon('right')+'</summary>'+bucketFiles(all)+'</details>').join('')+'</section>';
 box(panel,'研究分支',content,bt('placeGroup','调整归类','edit')+bt('close','返回','arrow','primary'))
}
function placement(rows){
 const r=rows[0];mapView.chosen=rows.map(a=>a.id);
 const fields=[['area','研究方向'],['topic','主题']].map(([k,t])=>'<label>'+t+'<input id="assign-'+k+'" maxlength="60" class="input" value="'+esc(r[k])+'" list="list-'+k+'"></label><datalist id="list-'+k+'">'+unique(S.items.map(a=>a[k])).map(v=>option(v,v,'')).join('')+'</datalist>').join('');
 box(modal,'调整归类','<p class="muted">这次调整影响 '+rows.length+' 条记录，后续扫描保留你的选择。合并到同一个方向和主题即可把它们放在一起。</p><div class="assign">'+fields+'</div>',bt('unplace','恢复自动分类','','plain')+bt('place','保存归类','check','primary'))
}
async function mapAction(k,x){
 const m=mapView;
 switch(k){
 case 'depth':if(!$('#canvas'))return;m.level=+x;m.open.clear();m.fit=true;return drawMap();
 case 'fit':m.fit=true;return transformMap();
 case 'actual':return zoomMap(1);
 case 'zoom':return zoomMap(m.scale*(x==='1'?1.25:.8));
 case 'mapFilter':m.filter=x;m.fit=true;m.open.clear();return render(false);
 case 'openNode':{
  const node=m.nodes[+x],oldY=node.y;m.open.set(node.key,!node.open);
  drawMap();if(!m.fit){m.y+=(oldY-node.y)*m.scale;transformMap()}return
 }
 case 'inspectNode':return showBranch(m.nodes[+x]);
 case 'topic':{const a=S.items.find(t=>t.id===x);return showBranch({label:a.topic,shape:'topic',rows:S.items.filter(r=>r.area===a.area&&r.topic===a.topic)})}
 case 'pathOf':await navigator.clipboard.writeText(S.items.find(a=>a.id===x).path);return note('已复制完整路径');
 case 'locate':return api('reveal',{id:x});
 case 'placeItem':return placement([S.items.find(t=>t.id===x)]);
 case 'placeGroup':return placement(m.story.rows);
 case 'place':case 'unplace':{
  let area=$('#assign-area').value.trim(),topic=$('#assign-topic').value.trim();
  if(k==='unplace')area=topic='';
  else if(!area||!topic)return note('请填写研究方向和主题');
  S=await api('move',{ids:m.chosen,area,topic});modal.close();panel.close();resetMap();render();return note('已更新知识树')
 }
 }
}

function devicePage(){
 return title('多设备','先在两台电脑上核对星标，预估有多少内容可以跳过。')+
 '<section class="card peer"><div class="between"><h2>星标去重预演</h2><span class="badge">仅本地比对</span></div>'+
 '<p>例如家里的电脑和办公室都保存了同一份周报模板。用相同的配对码生成清单，就能看出哪些版本相同。预演不会发送文件、修改索引或触发同步。</p>'+
 '<h3>1　第一台电脑生成配对码</h3><p>在两端都标星要比较的内容。生成一次配对码，通过可信渠道单独告诉另一台电脑的使用者。离开本页后需重新输入。</p>'+
 '<div class="flex"><input class="input grow" id="peerCode" maxlength="32" aria-label="一次性配对码" placeholder="在这里输入 32 位配对码" autocomplete="off" spellcheck="false">'+bt('peerNew','生成配对码','sync')+bt('peerCopy','复制','copy')+'</div>'+
 '<h3>2　导出第一台电脑的清单</h3><p>清单只含格式标识和带密钥的指纹，仍能反映数量和重复关系。请勿公开清单或配对码。</p>'+
 bt('peerExport','导出星标指纹清单','download','outline')+
 '<h3>3　在另一台电脑比对</h3><p>输入相同配对码，选择刚才的清单。同名同内容的文件可跨目录匹配，对话按平台、会话号和内容匹配。仅比较当前版本，不含价值说明。</p>'+
 '<input type="file" accept=".json" id="peerFile" hidden>'+bt('peerCompare','选择清单并比较','folder','primary')+'<div id="peerResult" role="status"></div></section>'+
 '<section class="card peer"><h2>联网自动去重计划</h2><p>将来同一空间内，电脑联网后先检查目标的成功回执，再领取尚未处理的版本。可邀请协作者或撤销设备。当前没有账户服务，预演结果不能证明笔记已送达。</p></section>'
}
function compareManifest(local,other){
 if(!other||other.format!==local.format||!Array.isArray(other.entries)||!other.entries.every(x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x)))throw Error('清单格式不正确，请选择造物簿导出的星标指纹清单');
 if(other.space!==local.space)throw Error('配对码不一致，请使用第一台电脑的配对码');
 const keys=new Set(other.entries),common=local.entries.filter(x=>keys.has(x)).length;
 return '本机独有 '+(local.entries.length-common)+' 项　·　相同版本 '+common+' 项　·　对方独有 '+(keys.size-common)+' 项'
}
async function deviceAction(k){
 const input=$('#peerCode'),output=$('#peerResult'),file=$('#peerFile');
 output.textContent='';
 if(k==='peerNew'){
  input.value=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('');
  return
 }
 const code=input.value.trim().toLowerCase();
 if(!/^[a-f0-9]{32}$/.test(code))return note('请先生成或输入配对码');
 if(k==='peerCopy'){await navigator.clipboard.writeText(code);return note('已复制配对码，请单独保管')}
 const local=await api('manifest',{code});
 if(!file.isConnected||input.value.trim().toLowerCase()!==code)return;
 if(k==='peerExport'){
  if(!local.entries.length)return note('请先标星一份原件仍在的资产');
  return saveFile('AssetDock-preview.json',JSON.stringify(local),'application/json')
 }
 file.value='';
 file.onchange=async()=>{
  const item=file.files[0];if(!item)return;
  if(item.size>16000000)return note('清单过大，请分批比对');
  try{output.textContent=compareManifest(local,JSON.parse(await item.text()))}
  catch(e){output.textContent=e instanceof SyntaxError?'清单格式不正确':e.message}
 };
 file.click()
}
