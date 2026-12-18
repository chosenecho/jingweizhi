"use strict";
mount('directory');
let directoryRows=[],directorySearch=[];
const DIRECTORY_DATA={sources:DIRECTORY_INDEX.sources,supplement:DIRECTORY_INDEX.supplement,records:[]};
function updateDirectoryRows(records){
 DIRECTORY_DATA.records=records;
 directoryRows=DIRECTORY_DATA.supplement.map(r=>r.slice());
 for(const r of records){const source=DIRECTORY_DATA.sources[r.source];directoryRows.push([r.category,r.name,r.host,r.region,r.arrangement,source.title,r.source_url,r.user,source.date,r.source,r.id])}
 directorySearch=directoryRows.map(r=>norm([r[0],r[1],r[2],r[3],r[4],r[5],r[7],...(ent[r[2]]||[]),...(ent[r[7]]||[])].join(' ')));
}
const countryFilter=$('countryFilter'),kindFilter=$('kindFilter'),dirQuery=$('dirSearch');
countryFilter.innerHTML=opt([['','全部国家和地区'],...Object.keys(ent).sort(byName).map(i=>[i,ent[i][0]])],'');
kindFilter.innerHTML=opt([['','全部类别'],...DIRECTORY_INDEX.categories.map(k=>[k,k])],'');
const sourceFilter=$('sourceFilter'),relationFilter=$('relationFilter');
sourceFilter.innerHTML=opt([['','全部来源'],['supplement','官方选例与欧盟关系'],...Object.entries(DIRECTORY_DATA.sources).map(([k,v])=>[k,v.title])],'');
const dirPath=d3.geoPath(d3.geoNaturalEarth1().fitExtent([[10,10],[950,440]],{type:'Sphere'}));
const dirShapes=d3.select('#dirMap').selectAll('path').data(world.features).join('path').attr('d',dirPath).attr('stroke','#fff').attr('stroke-width',.6);
dirShapes.append('title').text(f=>ent[f.properties.id]?.[0]||f.properties.unit);
let directoryPage=0,section='';
const sectionOf=t=>t==='国际组织'?'relations':['科研中心','科研组织'].includes(t)?'science':'sites';
const sectionNotes={sites:'设施与产区按来源收录。',science:'官方机构名录与 ROR 注册记录并列，名称相同的条目可能重叠。科研组织不等同于实体设施。',relations:'按用途或关系列区分成员、观察员与伙伴。G20 的欧盟和非盟成员、WTO 的欧盟成员单独说明，不计入国家筛选和导出。'};
const tabs=document.querySelectorAll('#dirSections button');
for(const tab of tabs)tab.onclick=()=>{section=tab.dataset.section;kindFilter.value=sourceFilter.value='';relationFilter.value='related';renderDirectory()};
let renderVersion=0;
if(MapViewLinks.returnURL(location.search)){
 const back=document.createElement('nav');
 MapViewLinks.appendReturn(back);
 $('dirMapObject').before(back);
}
const directoryFocus=document.createElement('section');
directoryFocus.id='directoryFocus';directoryFocus.hidden=true;$('dirMapObject').before(directoryFocus);
let mapObjectVersion=0;
async function renderMapObject(){
 const requested=new URLSearchParams(location.search).get('object'),version=++mapObjectVersion;
 const original=DIRECTORY_DATA.records.some(r=>r.id===requested);
 const panel=original?directoryFocus:$('dirMapObject');
 for(const node of [directoryFocus,$('dirMapObject')]){node.replaceChildren();node.hidden=true}
 if(!requested)return;
 panel.hidden=false;
 panel.textContent='正在查找共享地图对象…';
 const append=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;panel.append(e);return e};
 try{
  const index=globalThis.MAP_PLATFORM_INDEX;if(!index)throw Error('共享地图索引未加载');
  const params=new URLSearchParams(location.search);
  const object=await MapViewLinks.loadObject(index,requested,params.get('country')||params.get('id')||'',params.get('layers')||params.get('kind')||'',MapViewLinks.scriptLoader);
  if(version!==mapObjectVersion)return;
  panel.replaceChildren();
  if(!object)throw Error('未找到该对象，请核对链接或返回二维地图');
  if(!original)append('p','该对象不在原目录列表中。以下为共享地图对象，不计入原目录数量、筛选结果或 CSV 导出。');
  else append('p','共享地图对象详情。目录仍按原始来源记录计数，归并对象保留各条证据。');
  MapViewLinks.facts(panel,object);
  MapViewLinks.navigation(panel,MapViewLinks.links(location.search,object),'directory');
 }catch(error){if(version!==mapObjectVersion)return;panel.replaceChildren();append('h2','共享地图对象加载失败');append('p',error.message);const retry=append('button','重试共享对象');retry.onclick=renderMapObject;const back=append('a','返回二维地图');back.href=MapViewLinks.links(location.search).map}
}
async function renderDirectory(reset=true){
 const version=++renderVersion;
 $('dirSave').disabled=true;$('dirCount').textContent='正在加载匹配国家与来源的目录…';
 try{
  const records=await loadDirectory(countryFilter.value,sourceFilter.value);
  if(version!==renderVersion)return;
  updateDirectoryRows(records);
 }catch(error){
  if(version!==renderVersion)return;
  $('dirCount').textContent='目录加载失败，请重试。'+error.message;
  $('dirResults').innerHTML='<button id="dirRetry">重试加载</button>';
  $('dirRetry').onclick=()=>renderDirectory(reset);return;
 }
 renderLoadedDirectory(reset);
 renderMapObject();
}
function renderLoadedDirectory(reset=true){
 if(reset)directoryPage=0;
 for(const tab of tabs)tab.setAttribute('aria-pressed',String(section===tab.dataset.section));
 $('dirScope').textContent=sectionNotes[section]||'';
 const selected=countryFilter.value,kind=kindFilter.value,q=norm(dirQuery.value);
 const rows=directoryRows.filter(([type,name,id,area,detail,source,url,user],index)=>
  (!section||sectionOf(type)===section)&&(!selected||(relationFilter.value==='host'?selected===id:relationFilter.value==='user'?selected===user:selected===id||selected===user))&&(!kind||type===kind)&&(!sourceFilter.value||(directoryRows[index][9]||'supplement')===sourceFilter.value)&&directorySearch[index].includes(q));
 const requested=new URLSearchParams(location.search).get('object');
 if(requested&&!renderLoadedDirectory.restored){const n=rows.findIndex(r=>r[10]===requested);if(n>=0)directoryPage=Math.floor(n/100);renderLoadedDirectory.restored=true}
 const ids=new Set(rows.map(r=>r[2]));
 dirShapes.attr('fill',f=>ids.has(f.properties.id)?'#126b65':'#ccd9db').style('cursor',f=>ids.has(f.properties.id)?'pointer':'default').on('click',(_,f)=>{if(ids.has(f.properties.id)){countryFilter.value=f.properties.id;renderDirectory()}});
 $('dirCount').textContent=rows.length?`显示 ${rows.length} 条记录 · ${ids.size} 个所在国或关联方`:'当前条件下暂无记录，可重置后查看全部资料。';
 const pageSize=100,totalPages=Math.max(1,Math.ceil(rows.length/pageSize));directoryPage=Math.min(directoryPage,totalPages-1);
 $('dirPage').textContent=`第 ${directoryPage+1} / ${totalPages} 页，每页最多 ${pageSize} 条。导出包含全部筛选结果。`;
 $('dirPrev').disabled=directoryPage===0;$('dirNext').disabled=directoryPage===totalPages-1;
 $('dirPrev').onclick=()=>{directoryPage--;renderLoadedDirectory(false)};$('dirNext').onclick=()=>{directoryPage++;renderLoadedDirectory(false)};
 const state={...MapViewLinks.state(location.search),mapId:new URLSearchParams(location.search).get("mapId"),section,id:selected,kind,q:dirQuery.value,source:sourceFilter.value,relation:relationFilter.value,page:directoryPage+1};
 const url=new URL(location.href);url.search='';for(const [k,v] of Object.entries(state))if((v||k==='layers')&&!(k==='page'&&v===1)&&!(k==='relation'&&v==='related'))url.searchParams.set(k,v);
 if(url.href!==location.href)history.replaceState(null,'',url.href);
 const headers=['类别','名称','所在国或关联方','地区','用途或关系','来源','版本或时效'];
 $('dirResults').innerHTML='<table><thead><tr>'+headers.map(h=>`<th>${h}</th>`).join('')+'</tr></thead><tbody>'+rows.slice(directoryPage*pageSize,(directoryPage+1)*pageSize).map(([type,name,id,area,detail,source,url,user,date,key,objectId])=>`<tr${objectId&&objectId===requested?' aria-current="true"':''}><td>${esc(type)}</td><td>${esc(name)} ${objectId?`<a href="${esc(MapViewLinks.links(location.search,{id:objectId,country:id,category:type}).map)}">地图查看 ↗</a>`:""}</td><td><a href="${objectId?esc(MapViewLinks.links(location.search,{id:objectId,country:id,category:type}).profile):'profile.html?id='+id}">${esc(ent[id][0])}</a></td><td>${esc(area)}</td><td>${esc(detail)}</td><td>${link(url,source)} ${key?`<button class="link" data-source="${esc(key)}">口径</button>`:""}</td><td>${esc(date||"2026-12-14 官方选例")}</td></tr>`).join('')+'</tbody></table>';
 $('dirResults').querySelectorAll('[data-source]').forEach(button=>button.onclick=()=>{const s=DIRECTORY_DATA.sources[button.dataset.source];overlay(s.title,`<p>${esc(s.date)}</p><p>${esc(s.note)}</p><p>${esc(s.license)}</p><p>${link(s.url,'原始数据或官方目录')}</p><p>获取日期 ${esc(s.retrieved)}</p><code>${esc(s.sha256)}</code>`)})
 $('dirSave').disabled=!rows.length;
 $('dirSave').onclick=()=>saveCsv('directory.csv',[...headers,'网址','使用国代码','核对日期','范围'],rows.map(([type,name,id,area,detail,source,url,user,date,key])=>[type,name,ent[id][0],area,detail,source,date||'2026-12-14 官方选例',url,user||'','2026-12-14',key?DIRECTORY_DATA.sources[key].note:'官方选例']));
}
countryFilter.onchange=sourceFilter.onchange=()=>renderDirectory();
kindFilter.onchange=relationFilter.onchange=()=>renderLoadedDirectory();
let directorySearchTimer;
dirQuery.oninput=()=>{clearTimeout(directorySearchTimer);directorySearchTimer=setTimeout(()=>renderLoadedDirectory(),120)};
kindFilter.onchange=()=>{if(kindFilter.value)section=sectionOf(kindFilter.value);renderLoadedDirectory()};
$('dirClear').onclick=()=>{section='';countryFilter.value=kindFilter.value=dirQuery.value=sourceFilter.value='';relationFilter.value='related';renderDirectory()};
function restoreDirectory(){
 const p=new URLSearchParams(location.search);
 for(const [el,key] of [[countryFilter,'id'],[kindFilter,'kind'],[sourceFilter,'source'],[relationFilter,'relation']]){el.value=p.get(key)||(key==='relation'?'related':'');if(el.selectedIndex<0)el.selectedIndex=0;}
 section=kindFilter.value?sectionOf(kindFilter.value):Object.hasOwn(sectionNotes,p.get('section'))?p.get('section'):'';
 dirQuery.value=p.get('q')||'';const n=Number(p.get('page'));directoryPage=Number.isSafeInteger(n)&&n>0?n-1:0;renderDirectory(false);
}
restoreDirectory();
for(const event of ['pageshow','popstate'])addEventListener(event,()=>setTimeout(restoreDirectory,0));

$("dirCoverage").innerHTML=Object.values(DIRECTORY_DATA.sources).map(s=>`<article class="card"><h3>${esc(s.title)}</h3><p>${esc(s.date)}</p><p>${esc(s.note)}</p><p>${esc(s.license)}</p></article>`).join("");
