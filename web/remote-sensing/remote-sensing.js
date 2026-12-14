"use strict";
(()=>{
mount('remote-sensing');
const data=REMOTE_SENSING_DATA, records=data.records||[], estimates=data.estimates||[], targets=new Map((data.targets||[]).map(t=>[t.id,t]));
const controls={category:$('rsCategory'),country:$('rsCountry'),year:$('rsYear'),query:$('rsQuery')};
const countryName=c=>ent[c]?.[0]||c;
const unique=k=>[...new Set([...records,...estimates].map(r=>k==='year'?(r.observed_at||'').slice(0,4):r[k]).filter(Boolean))].sort();
controls.category.innerHTML=opt([['','全部类别'],...unique('category').map(v=>[v,v])],'');
controls.country.innerHTML=opt([['','全部国家'],...unique('country').map(v=>[v,countryName(v)])],'');
controls.year.innerHTML=opt([['','全部年份'],...unique('year').reverse().map(v=>[v,v])],'');
let page=1,filtered=[],filteredEstimates=[],selected=null,zoom=false;
const extent=r=>r.target_bbox||r.requested_bbox||targets.get(r.target_id||r.id)?.bbox;
function matches(r,isEstimate=false){const related=targets.get(r.target_id||r.id)||records.find(s=>s.item_id===r.item_id)||{};const category=r.category||related.category;return (!controls.category.value||category===controls.category.value)&&(!controls.country.value||r.country===controls.country.value)&&(!controls.year.value||(r.observed_at||'').startsWith(controls.year.value))&&norm([r.name,r.id,r.target_id,r.item_id,r.country,countryName(r.country),category].join(' ')).includes(norm(controls.query.value))&&(isEstimate||Number(r.cloud_cover_pct)<=$('rsCloud').value)}
const bboxText=b=>b?b.map(n=>Number(n).toFixed(4)).join(', '):'无查询窗口';
function drawMap(){
 if(!selected){$('rsMap').innerHTML='<p class="rs-empty">无匹配场景，暂无范围可预览。</p>';$('rsMapInfo').textContent='';$('rsMapScale').disabled=true;return}
 const target=extent(selected),scene=selected.bbox||target,basis=zoom&&target?target:scene;
 if(!basis){$('rsMap').innerHTML='<p>该场景无范围数据。</p>';return}
 $('rsMapScale').disabled=!target;$('rsMapScale').setAttribute('aria-pressed',String(zoom));$('rsMapScale').textContent=zoom?'查看整景范围':'放大查询窗口';
 const mid=(basis[1]+basis[3])/2,cos=Math.max(.2,Math.cos(mid*Math.PI/180)),span=Math.max((basis[2]-basis[0])*cos,basis[3]-basis[1],.001)*1.32,cx=(basis[0]+basis[2])/2,cy=mid;
 const x=v=>180+(v-cx)*cos/span*280,y=v=>150-(v-cy)/span*280;
 const rect=(b,cls)=>b?`<rect class="${cls}" x="${x(b[0])}" y="${y(b[3])}" width="${(b[2]-b[0])*cos/span*280}" height="${(b[3]-b[1])/span*280}"/>`:'';
 let grid='';for(let i=0;i<5;i++){const px=40+i*70,py=30+i*60;grid+=`<path d="M${px} 20V280M20 ${py}H340"/><text x="${px}" y="296" text-anchor="middle">${fmt(cx+(px-180)/280*span/cos,3)}°</text><text x="23" y="${py-4}">${fmt(cy-(py-150)/280*span,3)}°</text>`}
 $('rsMap').innerHTML=`<svg viewBox="0 0 360 310" role="img" aria-label="${esc(selected.name)}的整景范围与查询窗口示意"><defs><clipPath id="rsClip"><rect x="20" y="20" width="320" height="260"/></clipPath></defs><rect width="360" height="310" fill="#edf4f2"/><g class="rs-gridlines">${grid}</g><g clip-path="url(#rsClip)">${rect(scene,'rs-scene-box')}${rect(target,'rs-target-box')}</g><text x="329" y="18">北 ↑</text></svg>`;
 $('rsMapInfo').innerHTML=`<strong>${esc(selected.name)}</strong><br>${esc((selected.observed_at||'').slice(0,10))} · ${esc(countryName(selected.country))}<br><span class="note">查询窗口 ${esc(bboxText(target))}<br>整景范围 ${esc(bboxText(scene))}</span>`;
 document.querySelectorAll('[data-rs-scene]').forEach(b=>b.setAttribute('aria-pressed',String(filtered[Number(b.dataset.rsScene)]===selected)));
}
function renderCards(){const size=Number($('rsPageSize').value),pages=Math.max(1,Math.ceil(filtered.length/size));page=Math.min(page,pages);const start=(page-1)*size;
 $('rsTable').innerHTML=filtered.length?'<div class="remote-grid">'+filtered.slice(start,start+size).map((r,i)=>`<article class="remote-card"><p class="rs-card-meta">${esc(r.category)} · ${esc(countryName(r.country))}</p><h3>${esc(r.name)}</h3><p class="rs-date">${esc((r.observed_at||'').slice(0,10))}</p><div class="rs-scene-stats"><span>整景云量 <b>${fmt(r.cloud_cover_pct,2)}%</b></span><span>像元 <b>${fmt(r.gsd_m||10)} 米</b></span></div><p><span class="remote-badge">待影像测量 · 置信度未评级</span></p><button type="button" data-rs-scene="${start+i}" aria-pressed="${r===selected}">查看范围</button><details><summary>场景详情与来源</summary><dl><dt>平台</dt><dd>${esc((r.item_id||'').slice(0,3).replace('S2','Sentinel-2'))}</dd><dt>采集时间</dt><dd>${esc(r.observed_at)}</dd><dt>场景编号</dt><dd>${esc(r.item_id)}</dd><dt>整景范围</dt><dd>${bboxText(r.bbox)}</dd><dt>查询窗口</dt><dd>${bboxText(extent(r))}</dd></dl><p>元数据，不含设施测量数值。整景云量不能代表局部质量。</p><a href="${esc(r.catalog_url)}" target="_blank" rel="noopener noreferrer">场景元数据与资产 ↗</a></details></article>`).join('')+'</div>':'<div class="rs-empty"><h3>没有符合条件的场景</h3><p>可放宽年份、国家或云量条件，或重置筛选。</p><button type="button" data-rs-reset>重置筛选</button></div>';
 $('rsPage').textContent=`第 ${page} / ${pages} 页`;$('rsPrev').disabled=page===1;$('rsNext').disabled=page===pages;$('rsSaveScenes').disabled=!filtered.length;
 $('rsCount').textContent=`找到 ${filtered.length} / ${records.length} 个场景，${new Set(filtered.map(r=>r.id)).size} 个目标。本页 ${filtered.length?start+1:0}–${Math.min(start+size,filtered.length)} 条。`;
 document.querySelectorAll('[data-rs-scene]').forEach(b=>b.onclick=()=>{selected=filtered[Number(b.dataset.rsScene)];drawMap()});document.querySelectorAll('[data-rs-reset]').forEach(b=>b.onclick=reset);drawMap();
 syncState();
}
function renderEstimates(){
 $('rsEstimateCount').textContent=`当前筛选 ${filteredEstimates.length} / ${estimates.length} 个估计。所有结果均未校准，待人工复核。`;$('rsSaveEstimates').disabled=!filteredEstimates.length;
 $('rsEstimates').innerHTML=filteredEstimates.length?filteredEstimates.map(e=>{const v=e.result||{},excluded=v.total_pixels?100*v.excluded_pixels/v.total_pixels:0;const coverage=v.total_pixels?100*v.valid_pixels/v.total_pixels:0;const keys=['-0.1','0','0.1'];const vals=keys.map(k=>[k,v.threshold_sensitivity_pct?.[k]]);return `<article class="remote-notice"><p class="rs-card-meta">${esc(countryName(e.country))} · ${esc((e.observed_at||'').slice(0,10))}</p><h3>${esc(e.name)}</h3><p><span class="remote-badge">${esc(e.confidence||'未校准')} · ${esc(e.review_status||'待人工复核')}</span></p><div class="rs-estimate-stats"><div><span>水体候选面积</span><strong>${fmt(v.water_candidate_area_km2)}</strong><small>平方千米 · NDWI &gt; 0</small></div><div><span>有效像元面积</span><strong>${fmt(v.valid_area_km2)}</strong><small>平方千米</small></div><div><span>有效区域候选比例</span><strong>${fmt(v.water_candidate_pct,2)}%</strong><small>分母仅含有效像元</small></div></div><p class="rs-warning">质量提示 · 有效覆盖 ${fmt(coverage,1)}%，排除 ${fmt(excluded,1)}% 像元（${fmt(v.excluded_pixels)} / ${fmt(v.total_pixels)}）。${excluded>30?'大量像元被质量掩膜排除，':''}结果只适用于剩余有效区域。SCL 第 7 类（未分类）不按无效像元排除；固定测区是研究者选定的矩形范围，并非设施边界。没有真值样本，不能给出准确率。</p><h4>NDWI 阈值敏感性</h4><p class="note">阈值提高时，候选水体占有效像元比例的变化。三组阈值使用相同有效像元。</p><div class="rs-threshold" role="img" aria-label="${esc(vals.map(([k,n])=>'NDWI 大于 '+k+' 为 '+fmt(n)+'%').join('，'))}">${vals.map(([k,n])=>`<div><span>&gt; ${k}</span><div class="rs-bar-track"><div class="rs-bar" style="width:${Math.max(0,Math.min(100,Number(n)||0))}%"></div></div><b>${fmt(n,2)}%</b></div>`).join('')}</div><details><summary>方法、测区与复算凭据</summary><p>${esc(e.method)}</p><p>${esc(e.limitation)}</p><p>测区经纬范围 ${bboxText(e.requested_bbox)}。10 米像元，SCL 质量掩膜。固定矩形不代表设施边界或实际水面。</p><p>源像元校验码 <code>${esc(e.pixel_sha256)}</code></p><a href="${esc(e.catalog_url)}" target="_blank" rel="noopener noreferrer">原场景与资产 ↗</a>　<a href="remote-sensing-estimates.csv" download>下载完整估计 CSV</a></details></article>`}).join(''):'<div class="rs-empty"><h3>当前条件下没有像元估计</h3><p>检索到场景不代表已经计算估计，可尝试放宽国家、年份或搜索条件。</p></div>';
}
function render(){filtered=records.filter(r=>matches(r));const sort=$('rsSort').value;filtered.sort((a,b)=>sort==='cloud'?a.cloud_cover_pct-b.cloud_cover_pct:sort==='old'?a.observed_at.localeCompare(b.observed_at):b.observed_at.localeCompare(a.observed_at));filteredEstimates=estimates.filter(r=>matches(r,true));if(!filtered.includes(selected))selected=filtered[0]||null;renderCards();renderEstimates()}
function syncState(){
 const url=new URL(location.href);url.search='';
 const state={country:controls.country.value,category:controls.category.value,year:controls.year.value,q:controls.query.value,cloud:$('rsCloud').value,sort:$('rsSort').value,size:$('rsPageSize').value,page};
 for(const [k,v] of Object.entries(state))if(v&&!(k==='cloud'&&v==='100')&&!(k==='sort'&&v==='new')&&!(k==='size'&&v==='12')&&!(k==='page'&&v===1))url.searchParams.set(k,v);
 if(url.href!==location.href)history.replaceState(null,'',url.href);
}
function restore(){
 const p=new URLSearchParams(location.search);
 for(const [k,el] of Object.entries(controls)){el.value=p.get(k==='query'?'q':k)||'';if(el.tagName==='SELECT'&&el.selectedIndex<0)el.selectedIndex=0;}
 const cloud=p.get('cloud')??'100';$('rsCloud').value=Array.from($('rsCloud').options).some(o=>o.value===cloud)?cloud:'100';
 for(const [id,key,fallback] of [['rsSort','sort','new'],['rsPageSize','size','12']]){$(id).value=p.get(key)||fallback;if($(id).selectedIndex<0)$(id).value=fallback;}
 const n=Number(p.get('page'));page=Number.isSafeInteger(n)&&n>0?n:1;render();
}
function reset(){Object.values(controls).forEach(e=>e.value='');$('rsCloud').value='100';$('rsSort').value='new';page=1;render()}
Object.values(controls).forEach(e=>{e.addEventListener(e.tagName==='INPUT'?'input':'change',()=>{page=1;render()})});['rsCloud','rsSort'].forEach(id=>$(id).onchange=()=>{page=1;render()});$('rsReset').onclick=reset;$('rsPageSize').onchange=()=>{page=1;renderCards()};$('rsPrev').onclick=()=>{page--;renderCards()};$('rsNext').onclick=()=>{page++;renderCards()};$('rsMapScale').onclick=()=>{zoom=!zoom;drawMap()};
$('rsSaveScenes').onclick=()=>{const keys=['id','name','category','country','observed_at','item_id','cloud_cover_pct','gsd_m','target_bbox','bbox','measure_status','confidence','catalog_url'];saveCsv('remote-sensing-filtered-scenes.csv',keys,filtered.map(r=>keys.map(k=>Array.isArray(k==='target_bbox'?extent(r):r[k])?JSON.stringify(k==='target_bbox'?extent(r):r[k]):r[k])))};
$('rsSaveEstimates').onclick=()=>{const keys=['id','name','country','observed_at','item_id','requested_bbox','confidence','review_status','method','limitation','catalog_url','pixel_sha256'],values=['water_candidate_area_km2','valid_area_km2','water_candidate_pct','total_pixels','valid_pixels','excluded_pixels','threshold_sensitivity_pct'];saveCsv('remote-sensing-filtered-estimates.csv',[...keys,...values],filteredEstimates.map(r=>[...keys.map(k=>Array.isArray(r[k])?JSON.stringify(r[k]):r[k]),...values.map(k=>typeof r.result?.[k]==='object'?JSON.stringify(r.result[k]):r.result?.[k])]))};restore();
for(const event of ['pageshow','popstate'])addEventListener(event,()=>setTimeout(restore,0));
})();
