"use strict";
const $=id=>document.getElementById(id), all=(selector,root=document)=>Array.from(root.querySelectorAll(selector));
const esc=v=>String(v??"").replace(/[&<>"']/g,k=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[k]));
const fmt=(v,d=4)=>v==null||v===""?"—":typeof v==="number"?v.toLocaleString("zh-CN",{maximumFractionDigits:d}):String(v);
const norm=v=>String(v??"").normalize("NFKC").toLowerCase().replace(/[\s・·-]/g,"");
const pct=(v,d=1)=>Number.isFinite(v)?fmt(v,d)+"%":"—";
const diff=(end,start)=>Number.isFinite(end)&&Number.isFinite(start)&&start!==0?(end/start-1)*100:null;
const signed=(v,unit="",n=2)=>Number.isFinite(v)?(v>0?"+":"")+fmt(v,n)+unit:"—";
const years=[2021,2022,2023,2024,2025],params=new URLSearchParams(location.search);
const domains=["自然地理与环境","人口与城市","铁路","公路","水运","民航","能源与矿产","工业与制造业","农业、粮食与水","贸易与供应链","经济与财政","科技、教育与通信","国防政策与预算","危机与恢复","国际关系与援助"];
const route=(page,state={})=>page+".html"+(Object.keys(state).length?"?"+new URLSearchParams(state):"");
function link(url,label){return /^https?:\/\//i.test(url)?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="访问外部原文需要联网">${esc(label)} ↗（需联网）</a>`:esc(label)}
function opt(data,value){return data.map(([v,t])=>`<option value="${esc(v)}" ${String(value)===String(v)?"selected":""}>${esc(t)}</option>`).join("")}
function mount(active,footer=true){
 const items={world:"世界地图",profile:"国家档案",rankings:"指标与排名",directory:"设施与联系","remote-sensing":"遥感观测",compare:"国家比较",guide:"资料与来源",japan:"专题资料"};
 document.body.insertAdjacentHTML("afterbegin",`<a class="skip" href="#main">跳至主要内容</a><header class="mast"><div class="mast-in"><a href="index.html" class="brand" aria-label="经纬志首页"><svg aria-hidden="true" viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="1.75"><circle cx="20" cy="20" r="17"/><ellipse cx="20" cy="20" rx="8.5" ry="17" transform="rotate(27 20 20)"/><path d="M4 12q11 14 32 16M13 4q7 10 24 12M3 23q10 10 23 13"/><circle cx="31" cy="14.3" r="3" fill="#fff" stroke="#fff"/></svg>经纬志</a><button id="menu" class="menu" aria-controls="mainNav" aria-expanded="false">目录 ☰</button><nav aria-label="主导航" id="mainNav">${Object.entries(items).map(([k,v])=>`<a href="${k}.html" ${(active===k||(active==='index'&&k==='world'))?'aria-current="page"':""}>${v}</a>`).join("")}</nav><span class="mark"><b></b>2026.12</span></div></header>`);
 const menu=$("menu"),nav=$("mainNav");
 function toggle(open){nav.classList.toggle("open",open);menu.setAttribute("aria-expanded",open);menu.textContent=open?"收起 ×":"目录 ☰"}
 menu.onclick=()=>toggle(menu.getAttribute("aria-expanded")!=="true");
 document.addEventListener("keydown",e=>{if(e.key==="Escape"&&nav.classList.contains("open")){toggle(false);menu.focus()}});
 if(footer)document.body.insertAdjacentHTML("beforeend",`<footer class="site"><div class="container"><span>经纬志　/　2026.12.14 研究版　·　数据以各表观测期为准</span><span>本地浏览，外部来源链接需联网<a href="guide.html#terms">数据署名与许可</a><a href="#main">返回页首 ↑</a></span></div></footer>`)
}
function saveCsv(name,columns,rows){
 const cell=x=>{let v=x??"";if(typeof v==="string"&&/^[\s]*[=+@-]/.test(v))v="'"+v;return '"'+String(v).replaceAll('"','""')+'"'};
 const a=document.createElement("a");a.download=name;
 a.href=URL.createObjectURL(new Blob(["\uFEFF"+[columns,...rows].map(r=>r.map(cell).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"}));
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
function overlay(title,body){
 let d=$("popup");
 if(!d){d=document.createElement("dialog");d.id="popup";d.setAttribute("aria-labelledby","popTitle");document.body.append(d);d.addEventListener("click",e=>{if(e.target===d){let r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}})}
 d.innerHTML=`<div class="caption"><h2 id="popTitle">${esc(title)}</h2><form method="dialog"><button>关闭 ×</button></form></div><hr>${body}`;d.showModal();d.scrollTop=0;return d
}
function plotNumber(v,p){
 const x=Math.abs(v);
 if(x>0&&x<Math.pow(10,-p))return v.toExponential(1);
 for(const [base,unit] of [[1e12,"万亿"],[1e8,"亿"],[1e5,"万"]])if(x>=base)return fmt(v/(base===1e5?1e4:base),Math.max(2,Math.min(3,p)))+unit;
 return fmt(v,Math.min(p,x>=1e4?0:p))
}
function chart(values,{unit="",height=190,width=565,labels=true,bar=false,desc="",precision=2,research=false}={}){
 if(innerWidth<540)width=Math.min(width,400);
 const vals=values.map(p=>p[1]).filter(Number.isFinite);
 if(!vals.length)return '<p class="empty">所选时期没有可比观测。</p>';
 const hi=Math.max(...vals),lo=Math.min(...vals);
 let floor=bar?Math.min(0,lo):lo,ceil=bar?Math.max(0,hi):hi;
 if(research){
  const pad=Math.max((hi-lo)*.15,Math.max(Math.abs(lo),Math.abs(hi))*.05,1e-8);
  floor=lo-pad;ceil=hi+pad;
  if(lo>=0)floor=Math.max(0,floor);
  if(unit==="%"&&lo>=0&&hi<=100){floor=0;ceil=100;}
 }
 const margin=research?75:labels?51:36,left=margin,right=width-margin,top=30,bottom=height-37;
 const x=i=>values.length===1?width/2:left+(right-left)*i/(values.length-1);
 const y=v=>ceil===floor?(top+bottom)/2:bottom-(bottom-top)*(v-floor)/(ceil-floor);
 let html="",path="",pen=false;const every=Math.max(1,Math.ceil(values.length/(labels?(width<450?3:6):9)));
 const mid=(floor+ceil)/2;
 for(const v of new Set([floor,mid,ceil])){html+=`<line x1="${research?left:12}" x2="${width-12}" y1="${y(v)}" y2="${y(v)}"/>${research?`<text x="${left-8}" y="${y(v)+4}" text-anchor="end">${plotNumber(v,precision)}</text>`:""}`}
 if(floor<0&&ceil>0)html+=`<path stroke="#688d86" stroke-dasharray="3 5" d="M12 ${y(0)}H${width-12}"/>`;
 let pts="";
 values.forEach(([label,v],i)=>{
  const a=x(i),b=y(v),show=i===values.length-1||i%every===0&&i<values.length-every;
  if(show)pts+=`<text x="${a}" y="${height-10}" text-anchor="middle">${esc(label)}</text>`;
  if(!Number.isFinite(v)){pen=false;if(labels&&show)pts+=`<text x="${a}" y="${bottom-3}" text-anchor="middle">—</text>`;return}
  path+=(pen?" L":"M")+a+","+b;pen=true;
  let title=`<title>${esc(label)}　${fmt(v,6)} ${esc(unit)}</title>`;
  if(bar){const w=Math.max(1,Math.min(36,(right-left)/values.length*.72));pts+=`<rect x="${a-w/2}" rx="2" y="${Math.min(b,y(0))}" width="${w}" height="${Math.abs(y(0)-b)}" fill="${v<0?'#c46435':'#127466'}">${title}</rect>`}
  else pts+=`<circle class="dot" r="${values.length>23?3.1:5.2}" cx="${a}" cy="${b}">${title}</circle>`;
  if(labels&&show)pts+=`<text class="value" x="${a}" y="${bar&&v<0?b+14:b-11}" text-anchor="middle">${plotNumber(v,precision)}</text>`
 });
 const aria=desc+" "+values.map(p=>p[0]+" "+fmt(p[1],precision)).join("，")+" "+unit;
 return `<svg viewBox="0 0 ${width} ${height}" class="chart" role="img" aria-label="${esc(aria)}">${html}${!bar?`<path stroke="#067665" stroke-linecap="round" fill="none" stroke-width="2.6" d="${path}"/>`:""}${pts}</svg>`
}
const bundles=new Map();
function loadScript(file){
 if(!bundles.has(file))bundles.set(file,new Promise((resolve,reject)=>{
  const s=document.createElement("script");s.src=file;s.onload=resolve;s.onerror=()=>{bundles.delete(file);reject(new Error("无法读取 "+file+"，请检查解压内容。"))};document.head.append(s)
 }));return bundles.get(file)
}
function debounce(fn,ms=125){let timer;return (...args)=>{clearTimeout(timer);timer=setTimeout(()=>fn(...args),ms)}}
function sourceItem(s){return s?`<p>${link(s.url,s.title)}<br><span class="note">${esc(s.org)} · ${esc(s.time?.slice(0,10)||s.released||"人工查阅")}　${esc(s.license||s.terms)}</span></p>`:""}
function download(name,title){return `<a href="${esc(name)}" download>${esc(title)} ↓</a>`}
function numberTag(i){return String(i).padStart(2,"0")}
function selectMenu(node,items,initial){node.innerHTML=opt(items,initial);if(!node.value&&node.options.length)node.selectedIndex=0}

