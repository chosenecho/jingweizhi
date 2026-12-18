"use strict";
mount("urban");
(()=>{
 const [city,share,growth,total]=urbanKeys;
 const ranked=new Set(strength.countries);
 const labels=urbanGroups;
 const first=2021,last=2025;
 let id=currentCode,year=Number(params.get("y")??2024),group=params.get("group")??"all";
 let threshold=params.get("cut")==="0.01"?0.01:0;
 let rows,visible,selected;
 const period=()=>year>first?`${year-1}–${year}`:String(year);
 function fail(message){
  $("urbanError").hidden=false;
  $("urbanError").innerHTML=`<h1>城市化观察</h1><p>${esc(message)}</p><a href="world.html">返回地图</a>　<a href="urban.html">从默认示例开始</a>`;
 }
 if(invalidRequestedEntity)return;
 if(!urbanReady)return fail("这份数据缺少城市人口、增长率或城乡用电指标，无法进行完整核对。请使用包含这些指标的同版离线包。");
 if(!Number.isInteger(year)||year<first||year>last||(params.has("y")&&String(year)!==params.get("y"))||!known(labels,group)||
   (params.has("cut")&&params.get("cut")!=="0.01")||
   ["id","y","group","cut"].some(k=>params.getAll(k).length>1)){
  return fail("链接中的年份或筛选条件无效，未用其他查询替代。请核对原链接。");
 }
 const pair=[city,share,total];
 const fields=()=>[...(pair.map(k=>[k,year-1])),...urbanKeys.map(k=>[k,year]),...powerKeys.map(k=>[k,year])];
 function cell(code,k,y){
  return y<first?{status:"超出收录年份"}:strengthObservation(code,k,y);
 }
 function classify(code){
  const data=new Map(fields().map(([k,y])=>[k+y,cell(code,k,y)]));
  const at=(k,y=year)=>data.get(k+y);
  const value=(k,y=year)=>at(k,y).p?.value;
  const delta=k=>{
   const a=value(k,year-1),b=value(k);
   return Number.isFinite(a)&&Number.isFinite(b)?b-a:null;
  };
  const persons=delta(city),points=delta(share),national=delta(total),rate=value(growth);
  const reasons=[];
  if(year===first)reasons.push("上年超出收录范围");
  for(const [k,y] of fields()){
   if(y<first||powerKeys.includes(k)||at(k,y).p)continue;
   reasons.push(`${y} 年${strength.metrics[k].label}${at(k,y).status}`);
  }
  const direction=Math.abs(points)<threshold?0:Math.sign(points);
  const type=reasons.length?"missing":persons<0&&direction>0?"downUp":persons>0&&direction<0?"upDown":"other";
  const ratioNote=urbanRatioNote(code,year);
  return {id:code,at,value,persons,points,national,rate,reasons,type,ratioNote};
 }
 const precision=v=>Math.abs(v)>0&&Math.abs(v)<.001?7:3;
 const pp=v=>signed(v,"",precision(v));
 const colour=t=>t==="downUp"?"#ab4a17":t==="upDown"?"#3551a2":"#1b8175";
 function linkedNumber(row,k,y){
  const c=row.at(k,y),v=c.p?.value,m=strength.metrics[k];
  const digits=k===city||k===total?0:k===share&&Math.abs(row.points)<.001?7:precision(v);
  let label=c.p?fmt(v,digits)+(m.unit==="%"?"%":""):c.status;
  if(y<first)return "—";
  return `<button class="link" data-source="${k}" data-year="${y}" aria-label="${esc(m.label)} ${y} 年 ${esc(label)}，查看来源">${esc(label)}${c.flag?" *":""}</button>`;
 }
 function caseReading(r){
  if(r.reasons.length)return r.reasons.join("，")+"。该年不计入方向统计。";
  if(Math.abs(r.points)<threshold&&r.points!==0)return "按当前阈值，占比的微小变化视为持平，原始差值保留。";
  if(r.ratioNote)return "本组按来源公布的占比归类。用人数反算时，变化方向不同，详见下方核查提示。";
  if(r.type==="downUp"||r.type==="upDown"){
   const down=r.type==="downUp",rate=k=>Math.abs(diff(r.value(k),r.value(k,year-1)));
   const digits=Math.abs(rate(total)-rate(city))<.001?6:3;
   return `${down?"总人口降幅":"总人口增幅"}（${pct(rate(total),digits)}）大于城市人口的${down?"降幅":"增幅"}（${pct(rate(city),digits)}），因此城市人口占比${down?"上升":"下降"}。此处用人数之差除以上年人数，与上方的指数增长率算法不同。`;
  }
  const verb=n=>n===0?"持平":n>0?"上升":"下降";
  return `与上一年相比，城市人口${verb(r.persons)}，城市人口占比${verb(r.points)}。`;
 }
 function comparison(keys){
  const ids=[...new Set([id,"JPN","IND","USA"])].slice(0,3);
  const panel=year>first?{panel:period().replace("–","-"),focus:keys[0]}:{};
  return route("compare",{ids:ids.join(","),m:keys[0],joint:keys.slice(1).join(","),y:year,...panel,urbanGroup:group,...(threshold?{urbanCut:threshold}:{})})+"#jointPanel";
 }
 function renderCase(){
  const r=selected,scope=ranked.has(id)?"":" · 不计入国家样本";
  const values=[[city,"城市人口",signed(r.persons," 人",0)],[share,"城市化率",Number.isFinite(r.points)?pp(r.points)+" 个百分点":"—"],[total,"总人口",signed(r.national," 人",0)]];
  const lines=values.map(([key,label,change])=>`<div class="case-row">
   <div><span>${label}</span><strong>${change}</strong></div>
   <div>${linkedNumber(r,key,year-1)}<span aria-hidden="true">→</span>${linkedNumber(r,key,year)}</div>
  </div>`);
  $("caseStudy").innerHTML=`<div class="case-head"><h2 id="caseName">${esc(ent[id][0])}</h2><span>${id} · ${period()}${scope}</span></div>
   ${lines.join("")}
   <p class="case-growth">来源公布的城市人口年增长率　${linkedNumber(r,growth,year)}</p>
   <p id="caseReading">${esc(caseReading(r))}</p>${reviewHtml(id,growth,year)}`;
  const context={id,m:share,y:year};
  const map=route("world",{...context,focus:1});
  $("backMap").href=map;
  $("caseLinks").innerHTML=`<a href="${route("profile",context)}">国家档案</a><a href="${map}">在地图中看</a><a id="urbanCompare" href="${comparison(urbanKeys)}">联合比较与保存 →</a><button id="exportCase" class="link">导出此条目</button>`;
  $("exportCase").onclick=()=>download([r],id);
  for(const [page,url] of Object.entries({world:map,profile:route("profile",context),rankings:route("rankings",{m:share,y:year,focus:id}),compare:comparison(urbanKeys)})){
   $("mainNav").querySelector(`[href^="${page}.html"]`).href=url;
  }
  $("powerTitle").textContent=ent[id][0]+" · "+year+" 年电力可及率";
  $("powerCompare").href=comparison(powerKeys);
  const [all,urban,rural]=powerKeys;
  $("powerStats").innerHTML=powerKeys.map((k,i)=>{
   const v=r.value(k);
   return `<div><span>${["全国","城市","农村"][i]}</span>${linkedNumber(r,k,year)}
    <div class="meter" aria-hidden="true">${v==null?"":`<i style="width:${Math.min(100,Math.max(0,v))}%"></i>`}</div></div>`;
  }).join("");
  const warning=reviewHtml(id,all,year);
  const reason=[...new Set(powerKeys.map(k=>r.at(k).reason).filter(Boolean))].join("。");
  $("powerNote").innerHTML=warning||`<p>${[urban,rural].every(k=>r.at(k).p)?
    "城市减农村为 "+pp(r.value(urban)-r.value(rural))+" 个百分点。可及率无法反映停电时间或供电质量。":
    "没有可比的城乡两项，暂不计算差值。"+esc(reason)}${reason?"。":""}</p>`;
 }
 function renderPlot(){
  const panel=$("urbanPlot"),data=rows.filter(r=>r.type!=="missing");
  $("plotCount").textContent=`${data.length} / ${rows.length} 国可比 ↓`;
  if(!data.length){
   panel.innerHTML='<p class="no-sample">未收录上一年的完整数据，无法比较年度变化。<br>请选 2022 至 2025 年。</p>';
   return;
  }
  const width=Math.max(240,Math.floor(panel.clientWidth)),narrow=width<500;
  const height=narrow?300:348,left=narrow?38:45,right=width-16,top=33,bottom=height-47;
  const x=d3.scaleLinear().domain(d3.extent(data,r=>r.rate)).nice(narrow?4:7).range([left,right]);
  const y=d3.scaleLinear().domain(d3.extent(data,r=>r.points)).nice(5).range([bottom,top]);
  const highlight=data.find(r=>r.id===id);
  const svg=d3.create("svg").attr("viewBox",`0 0 ${width} ${height}`).attr("role","img")
   .attr("aria-label",`${year} 年 ${data.length} 国城市人口年增长率与占比变化散点图。数值与方向见下方名单。`);
  const rect=(a,b,c,d,fill)=>svg.append("rect").attr("x",a).attr("y",b).attr("width",Math.max(0,c-a)).attr("height",Math.max(0,d-b)).attr("fill",fill);
  const label=(tx,ty,text,anchor="start")=>svg.append("text").attr("x",tx).attr("y",ty).attr("text-anchor",anchor).text(text);
  const line=(a,b,c,d,axis)=>svg.append("line").attr("x1",a).attr("y1",b).attr("x2",c).attr("y2",d).attr("stroke",axis?"#697f7c":"#dbe4e1").attr("stroke-dasharray",axis?null:"2 3");
  rect(left,top,x(0),y(threshold),"#fff3e8");
  rect(x(0),y(-threshold),right,bottom,"#ecf0fc");
  for(const v of x.ticks(narrow?4:7)){
   line(x(v),top,x(v),bottom,v===0);label(x(v),bottom+17,v,"middle");
  }
  for(const v of y.ticks(5)){
   line(left,y(v),right,y(v),v===0);label(left-7,y(v)+4,v,"end");
  }
  label(0,14,"城市人口占比变化（百分点）").attr("class","axis-label");
  label(width-1,height-3,"城市人口年增长率（%）","end").attr("class","axis-label");
  const dots=svg.append("g").selectAll("circle").data(data).join("circle")
   .attr("cx",r=>x(r.rate)).attr("cy",r=>y(r.points)).attr("r",narrow?3.4:4.4)
   .attr("fill",r=>colour(r.type)).attr("opacity",r=>group==="all"||group===r.type||r.id===id ? 0.85 : 0.15)
   .attr("stroke","#fff").attr("stroke-width",.65).style("cursor","pointer")
   .on("click",(event,r)=>select(r.id));
  dots.append("title").text(r=>`${ent[r.id][0]} ${r.id} · ${pct(r.rate,3)} / ${pp(r.points)} 个百分点`);
  if(highlight){
   const a=x(highlight.rate),b=y(highlight.points),side=a>right-90?-1:1;
   const g=svg.append("g").attr("pointer-events","none");
   g.append("circle").attr("cx",a).attr("cy",b).attr("r",7).attr("fill",colour(highlight.type)).attr("stroke","#fff").attr("stroke-width",2);
   g.append("circle").attr("cx",a).attr("cy",b).attr("r",8).attr("fill","none").attr("stroke","#163842").attr("stroke-width",1.3);
   const tx=a+side*13,ty=b<top+23?b+20:b-12;
   label(tx,ty,ent[id][0].length>5?id:ent[id][0],side>0?"start":"end").attr("class","point-label");
  }
  panel.replaceChildren(svg.node());
 }
 function renderList(){
  const counts=Object.fromEntries(Object.keys(labels).map(k=>[k,k==="all"?rows.length:rows.filter(r=>r.type===k).length]));
  const valid=counts.all-counts.missing;
  $("urbanAnswer").textContent=valid?`${period()} 年，${valid} 个可比国家中有 ${counts.downUp} 国城市人口减少、占比上升，另有 ${counts.upDown} 国出现相反变化。`:
   "2021 年是本批数据的起点。可以查看当年原值，年度变化从 2022 年起计算。";
  $("urbanGroups").innerHTML=Object.entries(labels).map(([k,v])=>`<button data-group="${k}" aria-pressed="${k===group}">${v} ${counts[k]}</button>`).join("");
  visible=rows.filter(r=>group==="all"||r.type===group);
  $("urbanThreshold").checked=threshold>0;
  $("urbanExport").disabled=!visible.length;
  $("urbanListNote").textContent=`${period()} 年 · 当前显示 ${visible.length} / ${rows.length} 国。${threshold?"按 0.01 个百分点阈值归类。":"按未舍入的原始差值归类，微小变化也计入。"}导出包含本组全部行和各项原表标记。`;
  $("urbanList").innerHTML=`<table><thead><tr><th>国家</th><th>城市人口变化（人）</th><th>年增长率（%）</th><th>占比变化（百分点）</th><th>总人口变化（人）</th><th>方向或缺口</th></tr></thead>
   <tbody>${visible.map(r=>`<tr data-id="${r.id}" class="${r.type}" ${r.id===id?'aria-current="true"':""}>
    <th scope="row"><button class="link" data-select="${r.id}">${esc(ent[r.id][0])} <small>${r.id}</small></button></th>
    <td>${signed(r.persons,"",0)}</td><td>${signed(r.rate,"",precision(r.rate))}</td><td>${pp(r.points)}</td><td>${signed(r.national,"",0)}</td>
    <td>${r.reasons.length?esc(r.reasons.join("，")):labels[r.type]}${r.ratioNote?'<small class="data-caution">人数反算方向不同</small>':""}</td></tr>`).join("")}</tbody></table>${visible.length?"":"<p>该组没有国家。</p>"}`;
 }
 function download(records,scope){
  const meta=metrics[city];
  const fieldNames=fields().flatMap(([k,y])=>[k+"_"+y+"_"+metrics[k].unit,k+"_"+y+"_状态",k+"_"+y+"_排除原因",k+"_"+y+"_原表标记"]);
  const header=["代码","国家或地区","排名范围内","年份","城市人口变化（人）","占比变化（百分点）","总人口变化（人）","方向","不可比原因","占比持平阈值（百分点）",...fieldNames,"经纬志核查提示","来源","来源版本","来源SHA256","许可","许可链接"];
  saveCsv(`urban-${year}-${scope}.csv`,header,records.map(r=>[
   r.id,ent[r.id][0],ranked.has(r.id)?"是":"否",year,r.persons,r.points,r.national,labels[r.type],r.reasons.join("；"),threshold,
   ...fields().flatMap(([k,y])=>{const c=r.at(k,y);return [c.p?.value,c.status,c.reason,c.flag]}),
   ...reviewColumn([...urbanKeys,...powerKeys],r.id,year),meta.url,meta.release,meta.sha,meta.terms,meta.terms_url
  ]));
 }
 function save(){
  const target=new URL(urbanHref(id,year,group,threshold),location.href);
  $("urbanUrl").value=target.href;
  $("copyNotice").textContent=location.protocol==="file:"?"离线链接仅用于原目录。":"";
  try{target.hash=location.hash;history.replaceState(history.state,"",target.href)}catch{}
 }
 function render(){
  rows=strength.countries.map(classify);
  selected=rows.find(r=>r.id===id)||classify(id);
  all("#urbanYears button").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.y===year));
  $("urbanSearchInput").placeholder=ent[id][0]+" · 搜索国家或地区";
  $("urbanSearchInput").value="";
  renderList();renderCase();renderPlot();save();
 }
 function select(code){
  id=code;render();
 }
 $("urbanStudy").hidden=false;
 $("urbanYears").innerHTML=Array.from({length:last-first+1},(_,i)=>`<button data-y="${first+i}">${first+i}</button>`).join("");
 $("urbanYears").onclick=e=>{
  const b=e.target.closest("[data-y]");if(!b)return;
  year=+b.dataset.y;render();
 };
 all("[data-example]").forEach(b=>b.onclick=()=>{
  year=+b.dataset.y;group="all";threshold=0;select(b.dataset.example);
 });
 $("urbanGroups").onclick=e=>{
  const b=e.target.closest("[data-group]");if(!b)return;
  group=b.dataset.group;render();
  $("urbanGroups").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
 };
 $("urbanThreshold").onchange=()=>{threshold=$("urbanThreshold").checked ? 0.01 : 0;render()};
 $("urbanExport").onclick=()=>download(visible,group);
 $("urbanList").onclick=e=>{
  const b=e.target.closest("[data-select]");if(!b)return;
  select(b.dataset.select);
  $("caseName").tabIndex=-1;$("caseName").focus({preventScroll:true});
  $("caseStudy").scrollIntoView({block:"center"});
 };
 $("urbanScope").textContent=`沿用 ${ranked.size} 国的收录范围。两年城市人口、占比、总人口及末年城市人口增长率须全部有效。按口径排除与缺测分别记录，零值保留。用电条件单列，不影响这份名单。${strength.scope}`;
 $("urbanSources").innerHTML=[...urbanKeys,...powerKeys].map(k=>`<button class="link" data-source="${k}">${esc(strength.metrics[k].label)} ↗</button>`).join("");
 const meta=metrics[city];
 $("urbanLicence").innerHTML=`数据来自世界银行 WDI · ${esc(meta.release)} · ${link(meta.terms_url,meta.terms)}。年度差值、方向分类和核查提示由经纬志计算。星号表示原表标记，点击数值查看原文。`;
 $("urbanStudy").addEventListener("click",e=>{
  const source=e.target.closest("[data-source]");
  if(source)proof(source.dataset.source,source.dataset.year?id:null,Number(source.dataset.year));
 });
 $("copyUrban").onclick=async()=>{
  const url=$("urbanUrl").value;
  try{
   await navigator.clipboard.writeText(url);
   if($("urbanUrl").value===url)$("copyNotice").textContent="已复制。"+(location.protocol==="file:"?"离线链接仅用于原目录。":"");
  }catch{
   $("urbanUrl").select();$("copyNotice").textContent="链接已选中，请手动复制。";
  }
 };
 suggest("urbanSearch",select,{label:"搜索国家、地区或三位代码"});
 render();
 new ResizeObserver(renderPlot).observe($("urbanPlot"));
 window.addEventListener("pageshow",e=>{if(e.persisted)render()});
})();
