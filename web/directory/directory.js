"use strict";
mount('directory');
let directoryRows=[],directorySearch=[];
const DIRECTORY_DATA={sources:DIRECTORY_INDEX.sources,supplement:DIRECTORY_INDEX.supplement,records:[]};
function updateDirectoryRows(records){
 DIRECTORY_DATA.records=records;
 directoryRows=DIRECTORY_DATA.supplement.map(r=>r.slice());
 for(const r of records){const source=DIRECTORY_DATA.sources[r.source];directoryRows.push([r.category,r.name,r.host,r.region,r.arrangement,source.title,r.source_url,r.user,source.date,r.source])}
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
}
function renderLoadedDirectory(reset=true){
 if(reset)directoryPage=0;
 for(const tab of tabs)tab.setAttribute('aria-pressed',String(section===tab.dataset.section));
 $('dirScope').textContent=sectionNotes[section]||'';
 const selected=countryFilter.value,kind=kindFilter.value,q=norm(dirQuery.value);
 const rows=directoryRows.filter(([type,name,id,area,detail,source,url,user],index)=>
  (!section||sectionOf(type)===section)&&(!selected||(relationFilter.value==='host'?selected===id:relationFilter.value==='user'?selected===user:selected===id||selected===user))&&(!kind||type===kind)&&(!sourceFilter.value||(directoryRows[index][9]||'supplement')===sourceFilter.value)&&directorySearch[index].includes(q));
 const ids=new Set(rows.map(r=>r[2]));
 dirShapes.attr('fill',f=>ids.has(f.properties.id)?'#126b65':'#ccd9db').style('cursor',f=>ids.has(f.properties.id)?'pointer':'default').on('click',(_,f)=>{if(ids.has(f.properties.id)){countryFilter.value=f.properties.id;renderDirectory()}});
 $('dirCount').textContent=rows.length?`显示 ${rows.length} 条记录 · ${ids.size} 个所在国或关联方`:'当前条件下暂无记录，可重置后查看全部资料。';
 const pageSize=100,totalPages=Math.max(1,Math.ceil(rows.length/pageSize));directoryPage=Math.min(directoryPage,totalPages-1);
 $('dirPage').textContent=`第 ${directoryPage+1} / ${totalPages} 页，每页最多 ${pageSize} 条。导出包含全部筛选结果。`;
 $('dirPrev').disabled=directoryPage===0;$('dirNext').disabled=directoryPage===totalPages-1;
 $('dirPrev').onclick=()=>{directoryPage--;renderLoadedDirectory(false)};$('dirNext').onclick=()=>{directoryPage++;renderLoadedDirectory(false)};
 const state={section,id:selected,kind,q:dirQuery.value,source:sourceFilter.value,relation:relationFilter.value,page:directoryPage+1};
 const url=new URL(location.href);url.search='';for(const [k,v] of Object.entries(state))if(v&&!(k==='page'&&v===1)&&!(k==='relation'&&v==='related'))url.searchParams.set(k,v);
 if(url.href!==location.href)history.replaceState(null,'',url.href);
 const headers=['类别','名称','所在国或关联方','地区','用途或关系','来源','版本或时效'];
 $('dirResults').innerHTML='<table><thead><tr>'+headers.map(h=>`<th>${h}</th>`).join('')+'</tr></thead><tbody>'+rows.slice(directoryPage*pageSize,(directoryPage+1)*pageSize).map(([type,name,id,area,detail,source,url,user,date,key])=>`<tr><td>${esc(type)}</td><td>${esc(name)}</td><td><a href="profile.html?id=${id}">${esc(ent[id][0])}</a></td><td>${esc(area)}</td><td>${esc(detail)}</td><td>${link(url,source)} ${key?`<button class="link" data-source="${esc(key)}">口径</button>`:""}</td><td>${esc(date||"2026-12-14 官方选例")}</td></tr>`).join('')+'</tbody></table>';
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
