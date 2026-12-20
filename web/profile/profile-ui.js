"use strict";
mount("profile");
if(invalidRequestedEntity||(params.get("view")!=="study"&&rejectUnknownSelection("profile"))){
 document.querySelector('.country-heading').remove();
}else{
const pid=currentCode,[zhp,enp,localp]=ent[pid],studyMeta=PROFILES[pid];
const globalRows=Object.entries(obs[pid]||{});
const mode=params.get("view")==="study"&&studyMeta?"study":params.get("view")==="global"?"global":"strength";
const profileRoute=(id,view="strength")=>route("profile",{...(id===pid&&params.has("mapOrigin")?{...MapViewLinks.state(params),mapId:params.get("mapId")||pid}:{}),id,view,...(params.has("m")?{m:currentMetric}:{}),...(strengthMode()!=="latest"?{y:strengthMode()}:{})});
const allowedModes=["JPN","USA","KOR","PHL","ISR"];
document.title=zhp+" · 国家档案 · 经纬志";
$("profileTop").textContent=pid+"　/　"+[...new Set([enp,localp])].join("　·　");
$("countryName").textContent=zhp;
suggest("searchCountry",id=>{
 // Scrolling back to the search box can move the observer to the summary.
 const chapter=location.hash || $("countryJump").value;
 const anchor=mode==="strength"&&/^#domain-[0-7]$/.test(chapter)?chapter:"";
 location.href=profileRoute(id,mode)+anchor;
},{label:"切换国家或地区"});
const mapHref=route("world",{id:pid,focus:1,...(params.has("m")?{m:currentMetric}:{}),...(strengthMode()!=="latest"?{y:strengthMode()}:{})});
$("profileNav").innerHTML=`<a class="btn primary" href="${route('compare',{pair:[pid,pid==='USA'?'JPN':'USA'].join(','),ids:[pid,pid==='USA'?'JPN':'USA'].join(','),m:currentMetric,...(strengthMode()!=='latest'?{y:strengthMode()}:{from:'latest'})})}">比较国家</a><a class="btn" href="directory.html?id=${pid}">设施与对外联系 ↗</a>`+(geo[pid][0]?`<a class="quiet-link" href="${mapHref}">在地图中查看 ↗</a>`:"");
(async()=>{
 const state=MapViewLinks.state(location.search);
 if(!state.object){
  if(state.mapOrigin||state.preset||state.layers!=null){
   MapViewLinks.navigation($('profileNav'),MapViewLinks.links(location.search),'profile');
   MapViewLinks.appendReturn($('profileNav'));
  }
  return;
 }
 const box=document.createElement('div');box.setAttribute('aria-live','polite');$('profileNav').after(box);box.textContent='正在读取关联对象…';
 try{const object=await MapViewLinks.loadObject(globalThis.MAP_PLATFORM_INDEX,state.object,state.country,state.layers,MapViewLinks.scriptLoader);if(!object){box.textContent='未找到链接中的对象，请在二维地图核对筛选条件。';return}
 box.replaceChildren();box.append('关联对象');
 MapViewLinks.facts(box,object);
 MapViewLinks.navigation(box,MapViewLinks.links(location.search,object),'profile');
 MapViewLinks.appendReturn(box);
 }catch(error){box.textContent='对象加载失败，请检查离线包。'+error.message}
})();
const menuLink=page=>document.querySelector(`#mainNav a[href="${page}.html"]`);
if(urbanReady){
 const urban=document.createElement("a");
 urban.className="quiet-link";
 urban.href=urbanHref(pid,strengthMode());
 urban.textContent="城市化观察 ↗";
 $("profileNav").append(urban);
}
profileIdentity(pid,mapHref);
$("countryOverview").replaceChildren();
menuLink('world').href=mapHref;
menuLink('compare').href=$('profileNav').querySelector('a').href;
menuLink('rankings').href=strengthRankingUrl(pid,currentMetric);
menuLink('directory').href=route('directory',{id:pid});
$('notice').innerHTML=licenseNotice(pid);$("notice").hidden=!licenseNotice(pid);
function valuesFor(m){return Object.values(m).filter(Number.isFinite).length}
function setStats(items){$("profileStats").innerHTML=items.map(([a,b])=>`<div><span class="stat">${fmt(a)}</span><small>${esc(b)}</small></div>`).join("")}
const internationalSummary=()=>{
 if(!globalRows.length)return "跨国指标没有单列该地区。同名或所在国的数据未代填。地区地图另列可用的分区资料。";
 const main=["SP.POP.TOTL","NY.GDP.PCAP.KD","IT.NET.USER.ZS"];
 return main.filter(k=>obs[pid]?.[k]).map(k=>{
  let [y,v]=latestValue(pid,k),m=metrics[k];
  return `${y} 年${m.label}为 ${fmt(v,2)} ${m.unit}`
 }).join("。")+"。各指标的最近可用年可能不同。"
};
function available(){
 const fields=Object.values(metrics),series=[],sources=[];
 for(const m of fields){
  const v=obs[pid]?.[m.id];if(!v)continue;
  sources.push({id:m.id,title:m.source+" · "+m.en,org:m.provider,url:m.doc||m.url,released:m.release,terms:m.terms,sha256:m.sha});
  series.push({name:m.label,domain:m.domain,source:m.id,period:"年度",kind:m.source,locator:pid+" · "+m.id,values:v,unit:m.unit,flags:flags[pid]?.[m.id],note:m.id+"　·　"+m.en})
 }
 const sections=domains.map((name,j)=>{
  const d=j+1,list=series.filter(s=>s.domain===d),complete=list.filter(m=>years.every(y=>Number.isFinite(m.values[y]))).length;
  let primary=list.find(m=>m.source===currentMetric)||list.find(m=>years.every(y=>Number.isFinite(m.values[y])))||list[0];
  let n=list.reduce((a,r)=>a+valuesFor(r.values),0);
  const trend=primary?years.map(y=>[y,primary.values[y]]).filter(t=>Number.isFinite(t[1])):[];
  let text=list.length?`本领域有 ${list.length} 项指标、${n} 条观测，其中 ${complete} 项覆盖完整五年。`:"当前没有这一领域的跨国观测。";
  if(primary&&trend.length){
   const [y,v]=trend.at(-1),[y0,v0]=trend[0];text+=`${primary.name}${y0!==y?`在 ${y0} 年为 ${fmt(v0,3)} ${primary.unit}，`:""}${y} 年为 ${fmt(v,3)} ${primary.unit}。`
  }
  let limit=["各类面积定义不同。土地面积通常扣除内陆水域。","人口可能是年中估计值。与普查时点和常住人口概念分开读取。","线路公里统计路线长度，轨道公里会分别计算多条轨道。","道路等级、事故登记和运输统计的调查范围依来源而异。","装卸货重与集装箱标准箱数是不同的计量口径。","注册航空公司运输量与所在国机场吞吐量分开统计。","净进口占比可为负，表示该口径为净出口。","工业、制造业和高技术制造的分母并不相同。","基本饮水与安全管理饮水是不同服务级别。粮食调查可能给出上限。","货物、服务与国际收支口径有别。物流绩效为调查期指标。","当年美元受汇率及物价影响。实际变化优先比较不变价序列。","订阅数量可以超过人口总数。入学率、完成率的分母也不同。","跨国表只采用 Eurostat 政府职能分类的全国汇总。各国预算另见本国专题。","流离失所人次包含重复移动的可能。覆盖率和投入不能直接代表灾后恢复速度。","援助支出、受援、资金流量与人口存量不能合计。"][j];
  return {domain:d,text,limit,primary:primary?.name,more:primary?`<a href="${route("compare",{pair:[pid,pid==='USA'?'JPN':'USA'].join(','),ids:[pid,...allowedModes.filter(i=>i!==pid)].slice(0,5).join(','),m:primary.source,...(strengthMode()!=='latest'?{y:strengthMode()}:{})})}">比较${esc(primary.name)} →</a>`:""}
 });
 return {id:pid,title:zhp,series,sources,sections,highlight:params.get("m"),initial:series[0]?.domain}
}
function showCases(p){
 if(!p.cases.length)return;
 const lookup=Object.fromEntries(p.sources.map(s=>[s.id,s]));
 $("eventPane").hidden=false;
 $("events").innerHTML=p.cases.map(c=>`<article class="card"><div class="eyebrow">${esc(c.date)}</div><h3>${esc(c.name)}</h3><p>${esc(c.text)}</p>${c.limit?`<p class="note">${esc(c.limit)}</p>`:""}<details><summary>核对出处 · ${c.sources.length} 份</summary>${c.sources.map(k=>sourceItem(lookup[k])).join("")}</details></article>`).join("")
}
async function startProfile(){
 $("editions").innerHTML=`<a class="btn" href="${profileRoute(pid)}">八领域总览</a>`+(studyMeta?`<a class="btn ${mode==="study"?"primary":""}" href="${profileRoute(pid,"study")}">本国专题 · ${studyMeta.count}</a>`:"")+(globalRows.length?`<a class="btn ${mode==="global"?"primary":""}" href="${profileRoute(pid,"global")}">跨国口径 · ${globalRows.length}</a>`:"");
 if(mode==="strength"){
  const profileYear=strengthMode(),covered=Object.keys(strength.metrics).filter(k=>strengthPoint(pid,k,profileYear));
  const facts=['SP.POP.TOTL','SP.URB.TOTL.IN.ZS','NV.IND.MANF.ZS'].map(k=>{const p=strengthPoint(pid,k,profileYear),m=strength.metrics[k];return p&&m?`${p.year}年${m.label}${strengthDisplay(p.value)}${m.unit}${estimateLabel(p.flag)}`:null}).filter(Boolean);
  $("lead").textContent=facts.length?facts.join('，')+'。各项为已收录观测，详见口径与来源。':'当前条目关键指标覆盖有限，可查阅下方可用资料与收录范围。';
  $("countryOverview").innerHTML=strengthOverview(pid)+profileFindings(pid)+domainCards(pid);bindStrengthProof($("countryOverview"));
  $("countryContents").innerHTML='<span class="eyebrow">阅读目录</span><a href="#summaryTitle">国家概览</a>'+strength.domains.map((d,n)=>`<a href="#domain-${n}"><span>${numberTag(n+1)}</span>${esc(d)}</a>`).join('')+'<a href="#countryConnections">设施与对外联系 ↗</a>';
  $("countryConnections").innerHTML=`<div class="caption"><h2>设施与对外联系</h2></div>${directorySummary(pid)}<p><a class="btn" href="directory.html?id=${pid}">浏览全部关联记录 ↗</a> <a class="btn" href="districts.html?id=${pid}">地区人口与交通 ↗</a></p>`;
  $("edition").textContent="八大领域";
  $("scope").innerHTML=(profileYear==='latest'?'各指标使用最新可得年度观测。':`${esc(profileYear)} 年观测，缺失不以其他年份补齐。 <a href="${route('profile',{id:pid,m:currentMetric})}">切回最新可得</a>。`)+"* 表示原始资料附有脚注，可点击数值查阅。外部原文需联网。";
  $("profileStats").hidden=true;
  if(covered.length){$("explorer").innerHTML=strengthProfile(pid);if(params.has('m')&&!location.hash)requestAnimationFrame(()=>{const row=$('explorer').querySelector('tr.focus');if(row){row.tabIndex=-1;row.scrollIntoView({block:'center'});row.focus({preventScroll:true})}});}
  else{
   $("explorer").innerHTML=`<div class="empty"><h3>当前${profileYear==='latest'?'条目':esc(profileYear)+'年'}暂无关键指标</h3><p>未用其他国家或年份代填。可查阅本页相关资料与<a href="guide.html#coverage">收录范围</a>。</p></div><details id="emptyDomains"><summary>查看八领域待补充指标</summary>${strengthProfile(pid)}</details>`;
  }
  bindStrengthProof($("explorer"));
  bindProfileHistory($("explorer"),pid);
  const navLinks=[...$("countryContents").querySelectorAll('a[href^="#"]')];
  $("countryJump").innerHTML=opt(navLinks.map(a=>[a.hash,a.textContent]),'#summaryTitle');
  $("countryJump").onchange=()=>jumpCountry($("countryJump").value);
  function jumpCountry(hash){const target=document.querySelector(hash);if(!target)return;if(target.closest('#emptyDomains'))target.closest('details').open=true;history.replaceState(history.state,'',location.pathname+location.search+hash);target.scrollIntoView();target.setAttribute('tabindex','-1');target.focus({preventScroll:true});}
  [...navLinks,...document.querySelectorAll(".domain-cards a,.domain-return")].forEach(a=>a.onclick=e=>{e.preventDefault();jumpCountry(a.hash)});
  const observer=new IntersectionObserver(entries=>{const visible=entries.filter(e=>e.isIntersecting).sort((a,b)=>a.boundingClientRect.top-b.boundingClientRect.top)[0];if(!visible)return;const hash='#'+visible.target.id;navLinks.forEach(a=>{if(a.hash===hash)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});$("countryJump").value=hash;},{rootMargin:'-80px 0px -55% 0px'});
  navLinks.forEach(a=>{const target=document.querySelector(a.hash);if(target)observer.observe(target)});
  const targetHash=navLinks.some(a=>a.hash===location.hash)?location.hash:covered.length&&params.has('m')&&strength.metrics[currentMetric]?'#domain-'+strength.metrics[currentMetric].domain:null;
  if(targetHash)requestAnimationFrame(()=>jumpCountry(targetHash));
 }else if(mode==="study"){
  $("lead").textContent=studyMeta.lead;
  setStats([[studyMeta.count,"本国指标"],[studyMeta.full,"完整覆盖 2021–2025"],[studyMeta.observations,"逐年观测"],[studyMeta.sources,"出处记录"]]);
  $("edition").textContent="本国专题";
  $("scope").innerHTML=`按来源保留自然年、财年与期间口径。图中变化截至 2025 年内最后一个可用年度。2026 年另列，预算、快报与部分月份见各表。　${download("profile-"+pid+".json","专题 JSON")}　<a href="#eventPane">历史案例 ↓</a>`;
  await loadScript("profile-"+pid+".js");const p=window.nationalStudy;
  if(p.id!==pid)throw new Error("国家档案代码不一致");
  study("explorer",p);showCases(p)
 }else{
  $("lead").textContent=internationalSummary();
  if(!globalRows.length){
   $("profileStats").hidden=true;$("edition").textContent="收录范围";
   $("scope").innerHTML=`这里保留了可独立搜索的目录条目。<a href="guide.html#coverage">查看地图和统计覆盖差异 →</a>`;
   return
  }
  setStats([[globalRows.length,"跨国指标"],[globalRows.filter(([k,v])=>valuesFor(v)===5).length,"完整覆盖 2021–2025"],[globalRows.reduce((a,[k,v])=>a+valuesFor(v),0),"年度观测"],[new Set(globalRows.map(([k])=>metrics[k].domain)).size+" / 15","有值领域"]]);
  $("edition").textContent="跨国统计";
  $("scope").innerHTML='使用跨国发布机构的统一序列。同名指标按来源分开。上标「注」可查看原表脚注，破折号表示缺测。　<a href="guide.html#metrics">指标词典 →</a>';
  study("explorer",available())
 }
}
let filtered=[];
function directory(){
 let mode=$("category").value;
 filtered=matches($("filterDirectory").value).filter(i=>mode==="studied"?PROFILES[i]:mode==="stats"?obs[i]:mode==="map"?!obs[i]&&geo[i][0]:true);
 $("directoryCount").textContent=`${filtered.length} / ${ids.length} 条　·　${focusIds.length} 份本国专题`;
 $("directory").innerHTML=filtered.map(k=>`<a href="${profileRoute(k)}"><span>${esc(ent[k][0])}<small>${esc(ent[k][1])}</small></span><span class="dir-end">${k}${PROFILES[k]?"<i>专题</i>":obs[k]?Object.keys(obs[k]).length+" 项":"地理"}</span></a>`).join("")||'<p class="empty">没有匹配的条目。</p>'
}
$("filterDirectory").oninput=debounce(directory,80);$("category").onchange=directory;
$("exportDir").onclick=()=>saveCsv("directory.csv",["代码","中文","英文","当地名或英文回退","有图形","本国专题指标","跨国指标"],filtered.map(k=>[k,...ent[k].slice(0,3),geo[k][0],PROFILES[k]?.count||0,Object.keys(obs[k]||{}).length]));
if(mode!=="strength"){
 document.querySelector(".country-jump").hidden=true;
 $("countryContents").innerHTML=`<span class="eyebrow">国家档案</span><a href="${profileRoute(pid)}">← 返回八领域总览</a><a href="#explore">${mode==="study"?"本国专题":"跨国统计"}</a><a href="#publicMap">交通底图覆盖</a>`;
}
directory();startProfile().catch(e=>{$("explorer").textContent=e.message;console.error(e)});

function showNetwork(id){
 const z=MAP_COVERAGE.rows[id];
 const measure=(n,len)=>n?`${fmt(n)} 段 · 约 ${fmt(len,0)} 公里`:"底图未收录";
 $("publicMap").innerHTML=`<div class="caption"><h2>交通底图覆盖</h2><a href="guide.html#gis">查看图层与口径 →</a></div>`+(z?`<div class="duo"><div><h3>公路图线</h3>${measure(z[0],z[1])}</div><div><h3>铁路图线</h3>${measure(z[2],z[3])}</div></div>
 <p class="note">Natural Earth 小比例尺图线按简化国界裁切，段数和长度仅描述图面覆盖。短线及小岛可能漏绘，边界线可能重复。运营里程与年份请查统计表。</p>
 <div class="controls"><a class="btn" href="${mapHref}">在地图中查看 →</a> ${download("area_network.csv","分区汇总 CSV")} ${download("country_map.geojson","分区指标 GeoJSON")}</div>`:'<p>世界概览没有与此代码直接匹配的独立边界。保留单独统计条目。</p>')
}
showNetwork(pid);

}

