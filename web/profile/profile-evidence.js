"use strict";
function profileIdentity(id, href) {
 const region = {
  "South Asia":"南亚","East Asia & Pacific":"东亚与太平洋",
  "Middle East, North Africa, Afghanistan & Pakistan":"中东、北非、阿富汗与巴基斯坦",
  "Latin America & Caribbean":"拉丁美洲与加勒比","North America":"北美",
  "Sub-Saharan Africa":"撒哈拉以南非洲","Europe & Central Asia":"欧洲与中亚"
 }[geo[id]?.[1]?.trim()] || "地区未分组";
 const key="AG.SRF.TOTL.K2", mode=strengthMode();
 const p=strength.metrics[key] && strengthPoint(id,key,mode), rank=strengthRank(id,key,mode);
 const box=$("profileIdentity");
 const flag=typeof PROFILE_FINDINGS==="undefined"?"":PROFILE_FINDINGS.flags[id];
 box.innerHTML=`<span class="place-flag" role="img" aria-label="${esc(ent[id][0])}旗帜">${flag||""}</span>
 <span>${region}<br>国土表面积　${p?`<button class="link" data-strength-proof="${key}" data-year="${p.year}">${fmt(p.value,2)} km² · ${p.year} 年</button> ${rank?`第 ${rank.rank} / ${strengthRanks(key,mode).length} 位`:"未纳入排名"}`:"暂无数据"}</span>`;
 bindStrengthProof(box);
 if(!geo[id][0])return;
 const a=document.createElement("a");a.href=href;a.textContent="查看周边地图 ↗";box.prepend(a);
 // The overview remains usable while the optional map loads or if it fails.
 Promise.all([loadScript("d3.js"),loadScript("world.js")]).then(()=>{
  const parts=world.features.filter(f=>f.properties.id===id);
  if(!parts.length)return;
  const path=d3.geoPath(d3.geoEqualEarth().fitExtent([[2,2],[150,78]],{type:"Sphere"})).digits(1);
  const focus={type:"FeatureCollection",features:parts}, [x,y]=path.centroid(focus);
  a.innerHTML=`<svg viewBox="0 0 152 80" role="img" aria-label="查看${esc(ent[id][0])}周边地图"><path fill="#e0eeeb" d="${path({type:'Sphere'})}"/><path fill="#9fb8bd" d="${path(world)}"/><path fill="#125f59" d="${path(focus)}"/><circle cx="${x}" cy="${y}" r="3" fill="#b34e20" stroke="white"/></svg>`;
 }).catch(()=>{a.textContent="位置图未加载，打开地图 ↗"});
}

function findingRows(report,id,mode) {
 const rows=report.records[id]||{}, choices=mode==="latest"?Object.keys(rows).sort().reverse():[String(mode)];
 return ["tech","structure","trend"].flatMap(kind=>{
  const year=choices.find(y=>rows[y]?.[kind]);
  return year?[{kind,year,item:rows[year][kind],revision:rows[year].revision}]:[];
 });
}

function profileFindings(id) {
 if(typeof PROFILE_FINDINGS==="undefined")return '<p class="note">评价分片未加载，请核对离线包。下方可查看已收录指标。</p>';
 const report=PROFILE_FINDINGS;
 const findings=findingRows(report,id,strengthMode());
 if(!findings.length)return '<p class="note">当前缺少可比证据，暂不作评价。</p>';
 const proofButton=(k,y,v)=>`<button class="link" data-strength-proof="${k}" data-year="${y}">${y} 年 · ${esc(metrics[k].label)} ${strengthDisplay(v)} ${esc(metrics[k].unit)} · ${esc(metrics[k].source)} / ${esc(metrics[k].release)} ↗</button>`;
 const shareKey="NV.IND.MANF.ZS", scaleKey="NV.IND.MANF.CD";
 return '<section class="findings"><h3>关键发现</h3>'+findings.map(({kind,year,item,revision})=>{
  let title, body, limit;
  if(kind==="tech"){
   const sample=report.samples[year], pair=sample.rows[id],keys=["GB.XPD.RSDV.GD.ZS","SP.POP.SCIE.RD.P6"];
   const label=item.reviewed?(item.direction==="high"?"研发投入的相对优势":"研发投入的相对弱项"):"研发投入对照";
   const direction=item.direction==="high"?"均高于":item.direction==="low"?"均低于":"未同时高于或低于";
   title=`${label} · ${year} 年研发强度和人员密度${direction}样本中位数`;
   body=keys.map((k,i)=>`<p>${proofButton(k,year,pair[i])}<br>中位数 ${fmt(sample.medians[i],3)} ${esc(metrics[k].unit)}，本国减中位数 ${signed(pair[i]-sample.medians[i],i===0?" 个百分点":" 人/百万人",3)}</p>`).join("");
   body+=`<details><summary>同年两项均有数据的 ${Object.keys(sample.rows).length} 国 · 研发占比（%） / 每百万人研发人员数</summary>${Object.entries(sample.rows).map(([code,v])=>`<div>${esc(ent[code][0])} · ${v.join(" / ")}</div>`).join("")}</details>`;
   revision=sample.revision;
   limit="仅衡量资源投入，无法判断成果质量。两项分别取同一样本中位数，至少 20 国，排除补录、模型值及标有估算或断点的记录。"+(item.reviewed?"两项方向一致，样本版本已核对。":"仅列读数，不作强弱判断。");
  }else if(kind==="structure"){
   title=`工业结构 · ${year} 年制造业占 GDP 的 ${fmt(item[1],2)}%`;
   body=`<p>${proofButton(scaleKey,year,item[0])}</p><p>${proofButton(shareKey,year,item[1])}</p><meter min="0" max="100" value="${item[1]}" aria-label="制造业占 GDP 比重"></meter>`;
   limit="占比以当年本国 GDP 为分母。增加值按当年美元计，受汇率和价格影响，不能据此判断技术水平。";
  }else{
   const delta=item.at(-1)[1]-item[0][1];
   title=`工业变化 · ${item[0][0]}–${year} 年制造业占比 ${signed(delta," 个百分点",2)}`;
   body=chart(item,{unit:"%",desc:"制造业占 GDP 比重",width:480})+item.map(([y,v])=>`<p>${proofButton(shareKey,y,v)}</p>`).join("");
   limit="末年占比减首年占比。仅取同来源、脚注相同的连续三年及以上观测，断点后重新计算。";
  }
  return `<details data-kind="${kind}"><summary>${esc(title)}　· 查看依据</summary>${body}<p class="note">${limit}</p><small>规则 ${report.rule} · ${id}/${kind}/${year} · 证据版本 ${revision}</small></details>`;
 }).join("")+"</section>";
}

function domainBrief(id,n) {
 const keys=Object.keys(strength.metrics).filter(k=>strength.metrics[k].domain===n);
 const mode=strengthMode();
 const available=keys.filter(k=>strengthPoint(id,k,mode));
 const k=available.includes(domainPrimary[n])?domainPrimary[n]:available[0];
 if(!k)return "当前暂无可用观测，未用其他年份或国家代填。";
 const m=strength.metrics[k], p=strengthPoint(id,k,mode);
 return `${p.year} 年${m.label}为 ${strengthDisplay(p.value)} ${m.unit}${estimateLabel(p.flag)}。已收录 ${available.length} / ${keys.length} 项。`;
}

function domainCards(id){
 return '<nav class="domain-cards" aria-label="八领域摘要">'+strength.domains.map((d,n)=>`<a href="#domain-${n}"><strong>${numberTag(n+1)}　${esc(d)} ↘</strong>${esc(domainBrief(id,n))}</a>`).join("")+'</nav>';
}
