"use strict";
(()=>{
 const index=globalThis.MAP_PLATFORM_INDEX,bridge=globalThis.MapPlatformMap,spatial=globalThis.MapSpatial;
 const root=document.getElementById("mapPlatform");if(!root)return;
 if(!index||!bridge||!spatial){root.textContent="设施地图暂不可用，缺少索引、地图或空间计算资源。国家指标仍可使用。";return}
 if(!globalThis.MapFilters){root.textContent="设施筛选模块暂不可用。";return}
 const categories=index.categories||[],colors=Object.fromEntries(categories.map(c=>[c.id,c.color])),byCategory=new Map(categories.map(c=>[c.id,c]));
 const params=new URL(location.href).searchParams,hasLayers=params.has("layers");let propertyFilter,propertyFilterError="";try{propertyFilter=MapFilters.compile(params)}catch(error){propertyFilter=()=>false;propertyFilterError=error.message}
 const styles=MapLayers.settings(params,categories);
 const requestedOrder=(params.get("layerOrder")||"").split(",").filter(id=>byCategory.has(id));let layerOrder=[...new Set([...requestedOrder,...categories.map(c=>c.id)])];
 let chosen=new Set(hasLayers?params.get("layers").split(",").filter(id=>byCategory.has(id)):categories.filter(c=>c.count&&(styles.preset?.pattern||/机场/).test(c.label)).map(c=>c.id));
 if(index.aliases?.[params.get("object")]&&byCategory.has("科研组织"))chosen.add("科研组织");
 let filtered=[],generation=0,selected=null,page=1,measurement=[],measuring=false,drawing=false,drawPoints=[],viewTimer,comparisonObjects=[null,null];
 let spatialQuery=null,queryError="",complete=false,comparison=[null,null];
 let bounds=null;try{const b=JSON.parse(params.get("bbox"));if(Array.isArray(b)&&b.length===4&&b.every(Number.isFinite)&&Math.abs(b[0])<=180&&Math.abs(b[2])<=180&&b[1]>=-90&&b[3]<=90&&b[1]<=b[3])bounds=b}catch{}
 function validPoint(point){return Array.isArray(point)&&point.length===2&&point.every(Number.isFinite)&&Math.abs(point[0])<=180&&Math.abs(point[1])<=90}
 function validateQuery(value){
  if(!value||typeof value!=="object")throw Error("空间条件必须是有效对象。");
  if(value.relation&&!["intersects","within"].includes(value.relation))throw Error("线面关系无效。");
  if(value.type==="bounds"){const b=value.bounds;if(!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||Math.abs(b[0])>180||Math.abs(b[2])>180||b[1]<-90||b[3]>90||b[1]>b[3])throw Error("矩形需使用有效经纬度，南界不能大于北界。西界大于东界表示跨日期变更线。");spatial.queryAreaKm2(value);return value}
  if(value.type==="radius"){if(!validPoint(value.center)||!Number.isFinite(value.radiusKm)||value.radiusKm<0)throw Error("半径需为大于等于 0 的公里数，中心需为有效经纬度。");spatial.queryAreaKm2(value);return value}
  if(value.type==="polygon"){if(!Array.isArray(value.rings)||!value.rings.length||value.rings.some(r=>!Array.isArray(r)||r.length<3||!r.every(validPoint)))throw Error("多边形 JSON 需为环数组，每个环至少含三个有效的 [经度,纬度] 点。");spatial.queryAreaKm2(value);return value}
  if(value.type==="multipolygon"){spatial.queryAreaKm2(value);return value}
  throw Error("不支持的空间条件类型。")
 }
 if(params.has("spatial")){try{spatialQuery=validateQuery(JSON.parse(params.get("spatial")));bounds=null}catch(error){queryError="链接中的空间条件无效。"+error.message}}
 const pending=new Map(),cache=globalThis.MAP_PLATFORM_CHUNKS||(globalThis.MAP_PLATFORM_CHUNKS={});
 const element=(tag,text,parent,attributes={})=>{const e=document.createElement(tag);if(text!==null)e.textContent=text;Object.entries(attributes).forEach(([k,v])=>e.setAttribute(k,v));parent?.append(e);return e};
 const heading=element("div",null,root,{class:"platform-heading"});element("h2","设施与空间查询",heading);element("p","设施目录覆盖不完整。全球底图为概略资料。可开启人口格网及日本城市底图，256× 起按视图加载。全球视图显示聚合与定位锚点，8× 起按图层级别加绘可辨认的线面。设施坐标与精度遵循来源，未定位对象保留在列表。记录年份按资料记录日期匹配，不表示其中规模指标的观测年份。容量条件仅匹配明确标记为 MW 的历史装机观测。",heading,{class:"platform-note"});
 const viewLinks=element("nav",null,root,{id:"mapViewLinks",class:"platform-actions","aria-label":"携带地图筛选切换视图"});
 for(const [key,label] of [["globe","转到三维地球"],["profile","转到国家档案"],["directory","转到资料目录"]]){
  element("a",label,viewLinks,{"data-destination":key});
 }
 const controls=element("div",null,root,{class:"platform-controls"});
 function input(label,type,id){const wrap=element("label",label,controls);const e=element("input",null,wrap,{type,id});return e}
 const anchors=input("叠加蓝色定位锚点（含概略位置，重合点不代表同一设施，点击仍以聚合符号为准）","checkbox","mapAnchors");
 anchors.checked=params.get("mapAnchors")==="1";
 anchors.onchange=()=>{bridge.setAnchors(anchors.checked);save()};
 bridge.setAnchors(anchors.checked);
 const search=input("搜索设施与属性","search","facilitySearch");search.placeholder="名称、来源或属性";search.value=params.get("q")||"";
 const positionLabel=element("label","位置条件",controls),positionFilter=element("select",null,positionLabel,{id:"facilityPosition"});for(const [value,label] of [["","全部位置"],["located","有坐标"],["unlocated","无坐标"]])element("option",label,positionFilter,{value});positionFilter.value=params.get("position")||"";
 const recordYear=input("记录年份","number","facilityRecordYear");recordYear.min="1000";recordYear.max="9999";recordYear.placeholder="YYYY";recordYear.value=params.get("recordYear")||"";
 const capacityMin=input("装机规模下限 MW","number","facilityCapacityMin");capacityMin.min="0";capacityMin.step="any";capacityMin.value=params.get("capacityMin")||"";
 const capacityMax=input("装机规模上限 MW","number","facilityCapacityMax");capacityMax.min="0";capacityMax.step="any";capacityMax.value=params.get("capacityMax")||"";
 const recordStatus=input("记录状态","search","facilityRecordStatus");recordStatus.value=params.get("recordStatus")||"";recordStatus.placeholder="只匹配资料明示状态";
 const countryLabel=element("label","所在国家或地区",controls),country=element("select",null,countryLabel,{id:"facilityCountry"});element("option","全部国家或地区",country,{value:""});
 const countries=[...new Set((index.chunks||[]).flatMap(c=>c.countries||[]))].sort((a,b)=>countryName(a).localeCompare(countryName(b),"zh"));
 function countryName(id){return typeof ent!=="undefined"&&ent[id]?ent[id][0]+" · "+id:id}
 for(const id of countries)element("option",countryName(id),country,{value:id});country.value=countries.includes(params.get("country"))?params.get("country"):"";
 const opacity=input("设施透明度","range","facilityOpacity");opacity.min="0";opacity.max="100";opacity.value=String(Math.min(100,Math.max(0,Number(params.get("opacity")??85)||0)));
 const basePanel=element("fieldset",null,root,{class:"platform-categories",id:"baseLayerPanel"});
 element("legend","底图、覆盖与标注（固定层序）",basePanel);
 element("p","国家填色、底图、对象、标注分层绘制。底图仅作背景，不计入对象查询。对象图层可单独排序、调节透明度。",basePanel,{class:"platform-note"});
 const ticks={roads:"roadToggle",railroads:"railToggle",relief:"reliefToggle"},baseChecks=new Map();
 function opacityControl(parent,id,label){
  const wrap=element("label",label+"透明度",parent,{class:"platform-alpha"});
  const slider=element("input",null,wrap,{type:"range",min:"0",max:"100","aria-label":label+"图层透明度"});
  slider.value=String(styles.opacity[id]??100);
  const value=element("output",slider.value+"%",wrap);
  slider.oninput=()=>{styles.opacity[id]=Number(slider.value);value.textContent=slider.value+"%";bridge.setBase(styles.enabled,styles.opacity);save()};
 }
 function applyBase(metric){
  bridge.setBase(styles.enabled,styles.opacity,metric);
  for(const [id,check] of baseChecks){
   check.checked=styles.enabled.has(id);
   const tick=document.getElementById(ticks[id]);
   if(tick&&tick.checked!==check.checked){tick.checked=check.checked;tick.dispatchEvent(new Event("change"))}
  }
  document.getElementById("populationLegend").hidden=!styles.enabled.has("population");
 }
 function clearPreset(){styles.preset=null;for(const b of presetButtons)b.setAttribute("aria-pressed","false")}
 for(const {id,label,note} of MapLayers.baseLayers){
  const row=element("div",null,basePanel,{class:"platform-layer-row"});
  row.dataset.terms=(label+" "+note).toLocaleLowerCase();
  const wrap=element("label",null,row);
  const check=element("input",null,wrap,{type:"checkbox",id:"base-"+id});
  element("strong",label,wrap);baseChecks.set(id,check);
  element("small",note,row);
  if(id==="population"){
   const legend=element("div",null,row,{id:"populationLegend"});
   for(const [i,limit] of ["<1","1–<10","10–<100","100–<千","千–<万","≥万"].entries()){
    const item=element("span",null,legend);element("i",null,item).style.background=MapDetail.populationColors[i];element("span",limit,item);
   }
   element("a","格网与许可说明",row,{href:"guide.html#japan"});
  }
  if(id==="local")element("a","查阅日本地区地图与来源",row,{href:"regions.html"});
  opacityControl(row,id,label);
  check.onchange=()=>{
   clearPreset();MapDetail.retry();
   check.checked?styles.enabled.add(id):styles.enabled.delete(id);applyBase();save();
  };
  document.getElementById(ticks[id])?.addEventListener("change",e=>{
   if(check.checked===e.target.checked)return;
   check.checked=e.target.checked;check.onchange();
  });
 }
 const presetActions=element("div",null,root,{class:"platform-actions",id:"mapPresets","aria-label":"专题预设"});
 element("strong","专题预设",presetActions);
 root.insertBefore(presetActions,basePanel);
 const presetButtons=[];
 for(const preset of MapLayers.presets){
  const b=element("button",preset.label,presetActions,{type:"button","aria-pressed":String(styles.preset===preset)});
  presetButtons.push(b);
  b.onclick=()=>{
   clearPreset();styles.preset=preset;b.setAttribute("aria-pressed","true");
   chosen=new Set(categories.filter(c=>preset.pattern.test(c.id)).map(c=>c.id));
   styles.enabled=new Set(preset.base);syncChecks();page=1;
   applyBase(preset.metric);refresh();
  };
 }
 const fieldset=element("fieldset",null,root,{class:"platform-categories"});
 const layerSearch=input("查找图层或来源","search","facilityLayerSearch");
 layerSearch.placeholder="如 港口、航空、WRI";
 const aliases={"机场":"航空 交通 airport","港口":"海港 运输 交通 port","城市":"人口 city","科研组织":"科技 研究机构","科研中心":"科技 研究机构","能源设施":"发电站 电厂 电力 power","能源产区":"资源","军工企业":"国防工业","军工生产设施":"国防工业","军事基地":"军事设施","军贸公告":"国际军事关系","国际组织":"国际关系"};
 const layerNotice=element("p","",fieldset,{role:"status",class:"platform-note"});
 function findLayers(){
  const term=layerSearch.value.trim().toLocaleLowerCase();
  let matches=0;
  for(const row of root.querySelectorAll(".platform-layer-row")){
   row.hidden=!row.dataset.terms.includes(term);
   if(!row.hidden)matches++;
  }
  layerNotice.textContent=term?"找到 "+matches+" 个图层。查找仅调整此列表，已选图层保持不变。":"";
  layerNotice.hidden=!term;
 }
 layerSearch.oninput=findLayers;
 function renderCategories(){
  fieldset.replaceChildren();
  element("legend","设施图层与目录覆盖（从下至上）",fieldset);
  fieldset.append(layerNotice);
  for(const [at,id] of layerOrder.entries()){
   const category=byCategory.get(id),row=element("div",null,fieldset,{class:"platform-layer-row"});
   const label=element("label",null,row),check=element("input",null,label,{type:"checkbox",value:id});
   const spec=Object.values(index.vectorLayers?.sources||{}).find(v=>v.category===category.id);
   const domain=spec?.group||MapLayers.group(category.id);
   row.dataset.terms=[domain,category.label,aliases[id],...(category.sources||[]).map(s=>s.name)].join(" ").toLocaleLowerCase();
   check.checked=chosen.has(id);
   const swatch=element("i",null,label,{"aria-hidden":"true"});swatch.style.background=category.color;
   const count=category.objects??category.count;
   element("span",domain+" · "+category.label+" · "+count+"（有坐标 "+category.located+" / 无坐标 "+(count-category.located)+"）",label);
   check.onchange=()=>{clearPreset();check.checked?chosen.add(id):chosen.delete(id);page=1;refresh()};
   for(const [delta,text] of [[-1,"下移"],[1,"上移"]]){
    const button=element("button",text,row,{type:"button","aria-label":category.label+text});
    button.disabled=at+delta<0||at+delta>=layerOrder.length;
    button.onclick=()=>{
     const other=at+delta;
     [layerOrder[at],layerOrder[other]]=[layerOrder[other],layerOrder[at]];
     renderCategories();bridge.setObjects(filtered,{order:layerOrder});save();
     fieldset.querySelectorAll(".platform-layer-row")[other].querySelector("input").focus();
    };
   }
   opacityControl(row,id,category.label);
   if(category.sources){
    const info=element("details",null,row);
    element("summary","来源与覆盖 · "+(category.bytes/1048576).toFixed(2)+" MiB",info);
    element("p",category.regions+" 个国家或地区有可查询对象。体积为本层全部对象分片。资料日期可能为获取日或版本说明。",info);
    if(spec){
     element("p",spec.geometry+" · "+2**spec.minZoom+"× 起绘制 · "+spec.precision,info);
     element("p",spec.title+" · "+spec.version+" · "+spec.license,info);
    }
    if(category.count>count)element("p","另有 "+(category.count-count)+" 条无稳定 ID 的补充记录，仅计入目录覆盖，不参与查询和导出。",info);
    for(const source of category.sources)element("p",source.name+" · "+source.date+" · "+source.count+" 条",info);
   }
  }
  findLayers();
 }
 renderCategories();
 const actions=element("div",null,root,{class:"platform-actions"});
 function button(text,fn){const b=element("button",text,actions,{type:"button"});b.onclick=fn;return b}
 button("全部图层",()=>{clearPreset();chosen=new Set(categories.map(c=>c.id));syncChecks();page=1;refresh()});button("清空图层",()=>{clearPreset();chosen.clear();syncChecks();page=1;refresh()});
 button("按当前视图概略矩形查询",()=>{bounds=bridge.getBounds();spatialQuery=null;queryError="";page=1;refresh()});button("清除范围条件",()=>{bounds=null;spatialQuery=null;queryError="";page=1;refresh()});
 const measureButton=button("两点测距",()=>{drawing=false;drawButton.setAttribute("aria-pressed","false");measuring=!measuring;measurement=[];bridge.setMeasurement([]);measureButton.setAttribute("aria-pressed",String(measuring));measureNote.textContent=measuring?"请在地图上依次点击两点，测量球面最短距离。":"测距已清除。"});measureButton.setAttribute("aria-pressed","false");
 const drawButton=button("绘制多边形",()=>{measuring=false;measureButton.setAttribute("aria-pressed","false");drawing=true;drawPoints=[];bridge.setPolygon([]);drawButton.setAttribute("aria-pressed","true");measureNote.textContent="请在地图依次点击至少三个顶点，然后选择完成绘制。"});drawButton.setAttribute("aria-pressed","false");
 button("完成绘制",()=>{if(!drawing||drawPoints.length<3){measureNote.textContent="请先绘制至少三个顶点。";return}try{const next=withRelation({type:"polygon",rings:[drawPoints]});spatialQuery=next;bounds=null;queryError="";drawing=false;drawButton.setAttribute("aria-pressed","false");polygon.value=JSON.stringify(next.rings);page=1;measureNote.textContent="已应用绘制的多边形。边界为展开经纬度平面的直线，投影显示仅供参考。";refresh()}catch(error){invalidate(error.message)}});
 button("取消绘制",()=>{drawing=false;drawPoints=[];bridge.setPolygon([]);drawButton.setAttribute("aria-pressed","false");measureNote.textContent="已取消绘制，已应用的范围条件保持不变。"});
 const exportButton=button("导出全部筛选结果 CSV",exportCSV);
 const exportNote=element("span","",actions,{role:"status"});
 let exporting=false;
 const cancelButton=button("取消查询",()=>{
  if(exporting){supersede();cancelButton.disabled=true;exportButton.disabled=false;return}
  clearTimeout(debounce);supersede();complete=false;
  cancelButton.disabled=true;exportButton.disabled=true;
  status.textContent="查询已取消，保留前次结果。可重试加载或调整条件。";
 });
 cancelButton.disabled=true;
 button("重试加载",()=>refresh());
 const measureNote=element("p","可从列表定位设施，地图双击设施可聚焦。测距为球面直线距离，坐标精度影响结果。",root,{class:"platform-note",role:"status"});
 const status=element("p","",root,{role:"status",id:"facilityStatus"}),summary=element("p","",root,{class:"platform-note"});
 const breakdown=element("details",null,root,{id:"facilityBreakdown",class:"platform-note"});
 function showCoverage(rows,precisions,dates){
  breakdown.replaceChildren();
  element("summary","查看位置精度和资料日期分布",breakdown);
  for(const [label,group] of [["位置精度",precisions],["资料日期或来源版本",dates]]){
   element("strong",label,breakdown);
   const ul=element("ul",null,breakdown);
   for(const [name,count] of [...group].sort((a,b)=>b[1]-a[1]))element("li",name+" · "+count+" 条",ul);
  }
  breakdown.hidden=!rows.length;
 }
 breakdown.hidden=true;
 const queryPanel=element("fieldset",null,root,{class:"platform-query"});element("legend","输入空间查询条件",queryPanel);
 element("p","坐标使用 WGS84，经度在前、纬度在后。矩形边界含边界点，西界大于东界时跨日期变更线。多边形在展开的经纬度平面使用直线边，采用较短经度弧，支持外环和洞，含洞边界。环极选区需指定极点。线面按完整几何判断，定位锚点不代表地物范围。相交统计整对象属性，不按选区比例分摊。半径按球面最短距离计算。空间条件会替换上一空间条件，并与图层、国家和搜索共同生效。",queryPanel,{class:"platform-note",id:"facilityQueryHelp"});
 const coordinateInputs=element("div",null,queryPanel,{class:"platform-controls"});
 function queryInput(label,id,type="number"){const wrap=element("label",label,coordinateInputs),e=element("input",null,wrap,{type,id,"aria-describedby":"facilityQueryHelp"});e.step="any";return e}
 function queryOption(label,id,options,current){
  const select=element("select",null,element("label",label,coordinateInputs),{id});
  for(const [value,name] of options)element("option",name,select,{value});
  if(options.some(([id])=>id===current))select.value=current;
  select.onchange=()=>invalidate("空间输入已修改，请应用相应条件。");
  return select;
 }
 const relation=queryOption("线面关系","facilityRelation",[["intersects","相交（含触边）"],["within","完整落入（含边界）"]],spatialQuery?.relation||params.get("geometryRelation"));
 const pole=queryOption("多边形内侧","facilityPole",[["","常规多边形"],["north","包含北极"],["south","包含南极"]],spatialQuery?.pole);
 function withRelation(input){
  const query={...input};if(relation.value==="within")query.relation="within";else delete query.relation;
  if(["polygon","multipolygon"].includes(query.type)){
   if(pole.value)query.pole=pole.value;
   else delete query.pole;
  }
  return validateQuery(query);
 }
 const west=queryInput("西界经度","facilityWest"),south=queryInput("南界纬度","facilitySouth"),east=queryInput("东界经度","facilityEast"),north=queryInput("北界纬度","facilityNorth");
 [west,south,east,north].forEach((e,i)=>{e.min=String(i%2?-90:-180);e.max=String(i%2?90:180);e.value=String((spatialQuery?.type==="bounds"?spatialQuery.bounds:bounds||[-180,-90,180,90])[i])});
 const radius=queryInput("距所选设施半径（km）","facilityRadius");radius.min="0";radius.value=String(spatialQuery?.type==="radius"?spatialQuery.radiusKm:50);
 const polygonLabel=element("label","多边形 JSON 环数组，或 MultiPolygon 对象",queryPanel),polygon=element("textarea",null,polygonLabel,{id:"facilityPolygon",rows:"4","aria-describedby":"facilityQueryHelp"});polygon.value=JSON.stringify(spatialQuery?.type==="multipolygon"?spatialQuery:spatialQuery?.type==="polygon"?spatialQuery.rings:[[[110,20],[120,20],[120,30],[110,30]]]);
 const queryActions=element("div",null,queryPanel,{class:"platform-actions"});
 function queryButton(label,fn){const b=element("button",label,queryActions,{type:"button"});b.onclick=()=>{try{const next=withRelation(fn());spatialQuery=next;bounds=null;queryError="";page=1;refresh()}catch(error){invalidate(error.message)}};return b}
 function numeric(e){if(!e.value.trim())throw Error("请填写所有数值输入。");return Number(e.value)}
 function invalidate(message,spatialError=true){supersede();cancelButton.disabled=true;complete=false;if(spatialError)queryError=message;exportButton.disabled=true;status.textContent="筛选条件未应用。"+message;summary.textContent="列表与地图仍显示上一次有效结果，当前无法导出。请修正无效条件后重试。"}
 queryButton("应用经纬度矩形",()=>({type:"bounds",bounds:[west,south,east,north].map(numeric)}));
 queryButton("以所选设施为中心查询",()=>{if(!selected||!validPoint(selected.coordinates))throw Error("请先选择一个有有效坐标的设施作为半径中心。");return {type:"radius",center:selected.coordinates,radiusKm:numeric(radius)}});
 queryButton("应用多边形与洞",()=>{let input;try{input=JSON.parse(polygon.value)}catch{throw Error("多边形 JSON 格式有误，请输入环数组或 MultiPolygon 对象。")}return input?.type==="multipolygon"?input:{type:"polygon",rings:input}});
 for(const e of [west,south,east,north,radius,polygon])e.oninput=()=>invalidate("空间输入已修改，请应用相应条件。");
 const body=element("div",null,root,{class:"platform-body"}),listArea=element("div",null,body),list=element("ol",null,listArea,{id:"facilityResults"}),pager=element("div",null,listArea,{class:"platform-actions"}),details=element("section",null,body,{id:"facilityDetails","aria-label":"设施详情","aria-live":"polite"});element("p","选择设施查看来源、日期、位置精度及原始属性。",details);
 const clusterMenu=element("details",null,document.querySelector(".facility-map-note").parentElement,{id:"clusterMembers"});
 document.querySelector(".facility-map-note").after(clusterMenu);
 clusterMenu.hidden=true;
 function showCluster(members){
  clusterMenu.replaceChildren();clusterMenu.hidden=false;clusterMenu.open=true;
  element("summary","聚合中的 "+members.length+" 个对象",clusterMenu);
  const body=element("div",null,clusterMenu,{class:"platform-actions"});
  const more=element("button","继续展开",clusterMenu,{type:"button"});
  let next=0;
  more.onclick=()=>{
   for(const o of members.slice(next,next+30)){
    const b=element("button",o.category+" · "+o.name,body,{type:"button"});
    b.onclick=()=>{showDetails(o,true);details.scrollIntoView({block:"nearest"})};
   }
   next+=30;more.hidden=next>=members.length;
  };
  more.click();
 }
 const comparisonPanel=element("fieldset",null,root,{class:"platform-comparison"});element("legend","比较两组筛选结果",comparisonPanel);element("p","先筛选或选区，再分别保存 A、B。保存的是当时的结果快照，后续筛选不会修改它。数量仅代表收录记录，覆盖和位置精度可能不同，不能推断实际总量。",comparisonPanel,{class:"platform-note"});
 const comparisonActions=element("div",null,comparisonPanel,{class:"platform-actions"}),comparisonText=element("div","尚未保存比较结果。",comparisonPanel,{id:"facilityComparison",role:"status"});
 function renderComparison(){comparisonText.replaceChildren();for(let i=0;i<2;i++){const s=comparison[i];element("p",s?`${s.label} · ${s.count} 条记录，可定位 ${s.located}，无坐标 ${s.missing}。条件 ${s.condition}。分类 ${Object.entries(s.categories).map(([k,v])=>(byCategory.get(k)?.label||k)+" "+v).join("、")||"无"}`:`${i?"B":"A"} 尚未保存。`,comparisonText);
   if(s)for(const [label,group] of [["几何类型",s.geometryTypes],["精度",s.precisions],["资料日期",s.dates]]){
    if(!group)continue;
    const info=element("details",null,comparisonText);
    element("summary",s.label+" · "+label,info);element("p",Object.entries(group).map(([k,v])=>k+" "+v).join("、"),info);
   }
  }if(comparison.every(Boolean)){const result=MapAnalysis.compare(...comparison);element("p",`两组共有 ${result.both} 条相同 ID，A 独有 ${result.onlyA} 条，B 独有 ${result.onlyB} 条。按稳定 ID 比较，未核实的跨来源重复可能保留。相交统计整对象属性，不按选区比例分摊。`,comparisonText);for(const [label,snapshot] of [["A",comparison[0]],["B",comparison[1]]])for(const group of (snapshot.observationGroups||[]).slice(0,20))element("p",`${label} · ${group.category} · ${group.key} · ${group.unit} · ${group.date||"观测日期未知"}：有值 ${group.withValue}/${group.recordCount}，缺值 ${group.missing}，可汇总值 ${group.sum}。${group.notes||""}`,comparisonText);for(const [label,snapshot] of [["A",comparison[0]],["B",comparison[1]]])if(snapshot.omittedObservationGroups)element("p",`${label} 另有 ${snapshot.omittedObservationGroups} 个规模组未展开，观测日期未知的对象分别保留。`,comparisonText);const selectedObjects=[...new Map(comparisonObjects.flatMap(rows=>rows||[]).map(o=>[o.id,o])).values()],capacity=MapAnalysis.isComparable(selectedObjects,"power_capacity");element("p",capacity?"所选对象满足同类、单位与时期一致的比较条件。":"容量比较不可比。要求至少两个所选对象具有同类、同单位且相同的已知观测日期。",comparisonText)}}
 for(let i=0;i<2;i++){const label=i?"B":"A",b=element("button",`保存当前结果为 ${label}`,comparisonActions,{type:"button"});b.onclick=()=>{if(!complete||queryError){comparisonText.textContent="当前结果尚未完整加载或条件无效，不能保存。";return}const condition=JSON.stringify({categories:[...chosen].sort(),country:country.value||null,search:search.value.trim()||null,position:positionFilter.value||null,recordYear:recordYear.value||null,recordStatus:recordStatus.value||null,capacityMin:capacityMin.value||null,capacityMax:capacityMax.value||null,bounds:bounds||null,spatial:spatialQuery||null});comparison[i]=MapAnalysis.snapshot(filtered,label,condition,spatial);comparisonObjects[i]=filtered;renderComparison()}}
 const relations=index.relations||[],relationPanel=element("details",null,root,{class:"platform-relations"});
 element("summary",`国际组织、设施与贸易关系 · ${relations.length} 条`,relationPanel);
 element("p","关系来自已审核的目录记录，历史资料不代表当前部署。贸易按出口方到目的地列示，其他关系区分成员、使用方和所在方。关系示意不表示运输路线、权属或完整覆盖。",relationPanel,{class:"platform-note"});
 const relationSearch=element("input",null,relationPanel,{type:"search",placeholder:"搜索名称、国家代码、身份或来源","aria-label":"搜索关系"});
 const relationPager=element("div",null,relationPanel,{class:"platform-actions",role:"group","aria-label":"关系分页"});
 const relationPrevious=element("button","关系上一页",relationPager,{type:"button","aria-controls":"mapRelationResults"});
 const relationNext=element("button","关系下一页",relationPager,{type:"button","aria-controls":"mapRelationResults"});
 const relationStatus=element("p",null,relationPager,{role:"status"});
 const relationList=element("ol",null,relationPanel,{id:"mapRelationResults"});
 const relationPageSize=100;
 let relationRows=relations,relationPage=1,relationQuery=null;
 function renderRelations(){
  const query=relationSearch.value.trim().toLocaleLowerCase();
  if(query!==relationQuery){
   relationQuery=query;
   relationRows=query?relations.filter(r=>JSON.stringify(r).toLocaleLowerCase().includes(query)):relations;
   relationPage=1;
  }
  const total=relationRows.length,pages=Math.ceil(total/relationPageSize);
  const start=(relationPage-1)*relationPageSize,end=Math.min(start+relationPageSize,total);
  relationPrevious.disabled=relationPage<=1;
  relationNext.disabled=relationPage>=pages;
  relationStatus.textContent=total
   ?`共 ${total} 条，第 ${relationPage} / ${pages} 页，显示第 ${start+1}–${end} 条。`
   :"0 条符合条件，请调整搜索内容。";
  relationList.replaceChildren();
  relationList.start=start+1;
  for(const r of relationRows.slice(start,end)){
   const li=element("li",null,relationList,{"data-relation-id":r.id});
   element("span",`${r.name} · ${r.type} · ${r.country}${r.host?(r.type==="货物出口"?" → 目的地 ":" → 所在方 ")+r.host:""} · ${r.date||"日期未注明"}${r.historical?" · 历史资料":""} · ${r.detail} `,li);
   if(r.source_url)element("a","来源",li,{href:r.source_url,target:"_blank",rel:"noopener noreferrer"});
  }
  relationList.scrollTop=0;
 }
 relationPrevious.onclick=()=>{
  if(relationPrevious.disabled)return;
  relationPage--;renderRelations();
  if(relationPrevious.disabled)relationNext.focus();
 };
 relationNext.onclick=()=>{
  if(relationNext.disabled)return;
  relationPage++;renderRelations();
  if(relationNext.disabled)relationPrevious.focus();
 };
 relationSearch.oninput=()=>{relationPage=1;renderRelations()};
 relationPanel.addEventListener("toggle",()=>{if(relationPanel.open)renderRelations()});
 function syncChecks(){fieldset.querySelectorAll("input[type=checkbox]").forEach(e=>e.checked=chosen.has(e.value))}
 function save(){if(!complete)return;const url=new URL(location.href);url.searchParams.set("layers",[...chosen].sort().join(","));url.searchParams.set("layerOrder",layerOrder.join(","));for(const [k,v] of [["mapAnchors",anchors.checked?"1":""],["baseLayers",[...styles.enabled].join(",")||"none"],["layerOpacity",JSON.stringify(styles.opacity)],["preset",styles.preset?.id],["geometryRelation",relation.value],...Object.entries(bridge.getMetric()),["q",search.value],["country",country.value],["opacity",opacity.value],["bbox",bounds?JSON.stringify(bounds):""],["spatial",spatialQuery?JSON.stringify(spatialQuery):""],["object",selected?.id||""],["position",positionFilter.value],["recordYear",recordYear.value],["capacityMin",capacityMin.value],["capacityMax",capacityMax.value],["recordStatus",recordStatus.value]])v?url.searchParams.set(k,v):url.searchParams.delete(k);const view=bridge.getView();if(view.center?.every(Number.isFinite)){url.searchParams.set("mapCenter",view.center.map(n=>n.toFixed(6)).join(","));url.searchParams.set("mapZoom",view.zoom.toFixed(3));url.searchParams.set("mapProjection",view.projection)}try{history.replaceState(null,"",url)}catch{}
  if(globalThis.MapViewLinks){
   const links=MapViewLinks.fromMap(url.search,selected);
   for(const a of viewLinks.children)a.href=links[a.dataset.destination];
   for(const a of details.querySelectorAll("[data-view]"))a.href=links[a.dataset.view];
  }}
 function load(chunk){if(cache[chunk.key])return Promise.resolve(MapViewLinks.restoreRows(cache[chunk.key]));if(pending.has(chunk.key))return pending.get(chunk.key);
  const promise=new Promise((resolve,reject)=>{if(typeof chunk.file!=="string"||!/^[-a-zA-Z0-9_./]+\.js$/.test(chunk.file)||chunk.file.includes("..")||chunk.file.startsWith("/")){reject(Error("分片路径无效"));return}const script=document.createElement("script");let timer;const fail=()=>{clearTimeout(timer);script.remove();reject(Error("无法加载 "+chunk.file))};script.src=chunk.file;script.async=true;script.onload=()=>{clearTimeout(timer);script.remove();cache[chunk.key]?resolve(MapViewLinks.restoreRows(cache[chunk.key])):reject(Error("分片未提供对象 "+chunk.key))};script.onerror=fail;timer=setTimeout(fail,30000);document.head.append(script)}).finally(()=>pending.delete(chunk.key));pending.set(chunk.key,promise);return promise
 }
 function compilePropertyFilters(){const values=new URLSearchParams(location.search);for(const [key,input] of [["position",positionFilter],["recordYear",recordYear],["capacityMin",capacityMin],["capacityMax",capacityMax],["recordStatus",recordStatus]]){if(input.validity?.badInput)throw Error("请填写有效的筛选数值。");input.value?values.set(key,input.value):values.delete(key)}return MapFilters.compile(values)}
 let controller;
 function supersede(){
  if(exporting){exporting=false;exportNote.textContent="已取消导出。"}
  controller?.abort();return ++generation;
 }
 const pause=()=>globalThis.scheduler?.yield?globalThis.scheduler.yield():new Promise(resolve=>setTimeout(resolve,0));
 const collator=new Intl.Collator("zh");
 const compareNames=(a,b)=>collator.compare(a.name,b.name);
 async function sortResults(rows,token){
  // Bounded runs and a stable merge keep cancellation live for cached queries.
  const batch=4096;
  if(rows.length<=batch)return rows.sort(compareNames);
  let source=rows,target=new Array(rows.length),last=performance.now();
  for(let i=0;i<rows.length;i+=batch){
   const run=rows.slice(i,i+batch).sort(compareNames);
   for(let j=0;j<run.length;j++)rows[i+j]=run[j];
   if(performance.now()-last>16){await pause();if(token!==generation)return;last=performance.now()}
  }
  for(let step=batch;step<rows.length;step*=2){
   for(let start=0;start<rows.length;start+=step*2){
    const mid=Math.min(rows.length,start+step),end=Math.min(rows.length,mid+step);
    let i=start,j=mid;
    for(let k=start;k<end;k++){
     target[k]=j===end||i<mid&&compareNames(source[i],source[j])<=0?source[i++]:source[j++];
     if(k%8192===0&&performance.now()-last>16){await pause();if(token!==generation)return;last=performance.now()}
    }
   }
   [source,target]=[target,source];
  }
  return source;
 }
 async function refresh(){
  clearTimeout(debounce);
  try{propertyFilter=compilePropertyFilters();propertyFilterError=""}
  catch(error){propertyFilterError=error.message;invalidate(propertyFilterError,false);return}
  if(queryError){invalidate(queryError);return}
  const token=supersede();
  controller=new AbortController();
  const {signal}=controller;
  complete=false;exportButton.disabled=true;cancelButton.disabled=false;
  status.textContent="设施数据载入中…";
  const active=new Set(chosen),nation=country.value,query=search.value.trim().toLocaleLowerCase();
  const area=spatialQuery||(bounds?{type:"bounds",bounds,relation:relation.value}:null);
  const rectangle=area?.type==="bounds"?area.bounds:null;
  const chunks=(index.chunks||[]).filter(c=>c.categories.some(id=>active.has(id))&&
   (!nation||c.countries.includes(nation))&&(!rectangle||spatial.intersectsChunk(c.bounds,rectangle)));
  const objects=new Map();
  let failed=0,lastYield=performance.now();
  // Refill a bounded request window before filtering. Keep source order even
  // when later scripts arrive first, and settle outstanding failures on cancel.
  const windowSize=32,queue=[];
  function schedule(i){
   if(i<chunks.length)queue.push(load(chunks[i]).catch(()=>null));
  }
  for(let i=0;i<windowSize;i++)schedule(i);
  for(let i=0;i<chunks.length;i++){
    const rows=await queue.shift();
    if(token!==generation)return;
    schedule(i+windowSize);
    if(!rows){failed++;continue}
    for(let j=0;j<rows.length;j++){
     if(j%128===0&&performance.now()-lastYield>18){
      await pause();
      if(token!==generation)return;
      lastYield=performance.now();
     }
     const object=rows[j];
     if(!active.has(object.category)||(nation&&object.country!==nation)||!propertyFilter(object))continue;
     if(query&&!JSON.stringify(object).toLowerCase().includes(query))continue;
     objects.set(object.id,object);
    }
  }
  let next=[...objects.values()];
  if(area){
   status.textContent="正在计算空间条件…";
   try{
    next=await spatial.queryAsync(next,area,{signal,onProgress:(done,total)=>{
     if(token===generation)status.textContent="正在计算空间条件 "+done+" / "+total;
    }});
   }catch(error){if(token===generation)invalidate(error.message);return}
   if(token!==generation)return;
  }
  status.textContent="正在整理筛选结果…";
  next=await sortResults(next,token);
  if(token!==generation)return;
  const stats={locatedCount:0,categories:Object.create(null)},precisions=new Map(),dates=new Map();
  for(let i=0;i<next.length;i++){
   const row=next[i];
   if(row.coordinates||row.geometry)stats.locatedCount++;
   stats.categories[row.category]=(stats.categories[row.category]||0)+1;
   const precision=row.precision||"未注明",date=row.date||"未注明";
   precisions.set(precision,(precisions.get(precision)||0)+1);dates.set(date,(dates.get(date)||0)+1);
   if(i%8192===0&&performance.now()-lastYield>18){await pause();if(token!==generation)return;lastYield=performance.now()}
  }
  cancelButton.disabled=true;filtered=next;clusterMenu.hidden=true;
  const located=stats.locatedCount;
status.textContent=`${filtered.length} 个筛选结果 · 可定位 ${located} · 无坐标 ${filtered.length-located}`+(failed?` · ${failed} 个分片加载失败，结果不完整，请重试。`:"");
  complete=!failed;exportButton.disabled=Boolean(failed);let areaText="";try{const areaQuery=spatialQuery||(bounds?{type:"bounds",bounds}:null);if(areaQuery)areaText=`估算区域面积 ${spatial.queryAreaKm2(areaQuery).toLocaleString("zh-CN",{maximumFractionDigits:1})} km²（球面近似）。`}catch(error){areaText="区域面积无法计算。"}summary.textContent=(spatialQuery?(spatialQuery.type==="bounds"?"经纬度矩形 "+JSON.stringify(spatialQuery.bounds):spatialQuery.type==="radius"?"球面半径 "+spatialQuery.radiusKm+" km，中心 "+spatialQuery.center.join(", "):spatialQuery.type==="multipolygon"?`多部件多边形 ${spatialQuery.polygons.length} 个`:spatialQuery.type==="polygon"?"多边形，外环 1 个、洞 "+(spatialQuery.rings.length-1)+" 个":"空间查询")+"。无坐标对象不参与空间查询。 ":"")+(bounds?`概略经纬度矩形条件 [${bounds.map(n=>n.toFixed(3)).join(", ")}]。无坐标对象不参与范围查询。矩形由视图采样转换，曲线投影下与屏幕边缘可能有差异。 `:"")+areaText+"线面按"+(relation.value==="within"?"完整落入":"相交")+"统计整对象属性，不按选区比例分摊。统计仅代表已收录且符合条件的对象，缺失不表示不存在。科研组织等资料可能使用城市级概略坐标，重合点不表示共同设施。 当前分类计数 "+Object.entries(stats.categories).map(([key,value])=>(byCategory.get(key)?.label||key)+" "+value).join("、");
  if(selected&&!filtered.some(o=>o.id===selected.id)){selected=null;details.replaceChildren();element("p","原对象不在当前筛选结果中。",details)}
  bridge.setObjects(filtered,{opacity:Number(opacity.value)/100,colors,order:layerOrder,select:showDetails,cluster:showCluster,selected:selected?.id||null});renderList();showCoverage(filtered,precisions,dates);
  const restore=index.aliases?.[params.get("object")]||params.get("object");if(restore&&!selected){const object=filtered.find(o=>o.id===restore);if(object)showDetails(object,false)}save()
 }
 function renderList(){list.replaceChildren();pager.replaceChildren();page=Math.min(page,Math.max(1,Math.ceil(filtered.length/50)));const begin=(page-1)*50;list.start=begin+1;
  for(const object of filtered.slice(begin,begin+50)){const row=element("li",null,list);const b=element("button",object.name,row,{type:"button"});b.onclick=()=>showDetails(object,true);element("small",` ${byCategory.get(object.category)?.label||object.category} · ${countryName(object.country||"未注明")} · ${object.coordinates?"有坐标":"未定位"}`,row)}
  if(!filtered.length)element("li","当前条件下无对象。可调整图层、国家、搜索或范围条件。",list);
  const previous=element("button","上一页",pager,{type:"button"});previous.disabled=page===1;previous.onclick=()=>{page--;renderList()};element("span",`${page} / ${Math.max(1,Math.ceil(filtered.length/50))} 页，每页最多 50 条`,pager);const next=element("button","下一页",pager,{type:"button"});next.disabled=begin+50>=filtered.length;next.onclick=()=>{page++;renderList()}
 }
 function showDetails(object,focus=false){selected=object;details.replaceChildren();element("h3",object.name,details);const dl=element("dl",null,details);for(const [key,value] of [["对象 ID",object.id],["类别",byCategory.get(object.category)?.label||object.category],["所在国家或地区",countryName(object.country||"未注明")],["资料日期",object.date||"未注明"],["记录状态",object.status||"未注明"],["位置精度",object.precision||"未注明"],["几何",object.geometry?.type|| (object.coordinates?"Point":"未定位")],[object.geometry?"定位锚点":"坐标",object.coordinates?object.coordinates.join(", "):"未提供坐标，无法地图定位"],["来源",object.source||"未注明"]]){element("dt",key,dl);element("dd",typeof value==="object"?JSON.stringify(value):String(value),dl)}
  if(object.source_url){try{const url=new URL(object.source_url);if(["https:","http:"].includes(url.protocol))element("a","查看原始来源",details,{href:url.href,target:"_blank",rel:"noopener noreferrer"})}catch{}}
  if(object.observations?.length){element("h4","规模与观测",details);for(const observation of object.observations){element("p",`${observation.key}：${observation.value} ${observation.unit} · 观测日期 ${observation.date||"未知"} · 来源版本 ${observation.source_date||"未注明"}。${observation.notes||""}`,details);if(observation.source?.url){const link=element("a","观测来源",details,{href:observation.source.url,target:"_blank",rel:"noopener noreferrer"});link.dataset.sourceId=observation.source.id}}}
  if(globalThis.MapViewLinks){const links=MapViewLinks.links(location.search,object),nav=element("nav",null,details,{class:"platform-actions","aria-label":"关联视图"});for(const [key,label] of [["globe","三维地球"],["profile","国家档案"],["directory","目录记录"]])if(links[key])element("a",label,nav,{href:links[key],"data-view":key})}
  const edges=relations.filter(r=>r.object_id===object.id);if(edges.length){element("h4","来源记录中的关系",details);for(const r of edges)element("p",`${r.type} · ${r.country}${r.host?(r.type==="货物出口"?" → 目的地 ":" → 所在方 ")+r.host:""} · ${r.date||"日期未注明"}${r.historical?" · 历史资料":""} · ${r.detail}`,details)}
  if(object.properties&&Object.keys(object.properties).length){element("h4","原始属性",details);const props=element("dl",null,details);for(const [k,v] of Object.entries(object.properties)){element("dt",k,props);element("dd",typeof v==="object"?JSON.stringify(v):String(v??"未注明"),props)}}
  if(object.coordinates){const b=element("button","聚焦此设施",details,{type:"button"});b.onclick=()=>bridge.focus(object);if(focus)bridge.focus(object)}bridge.setObjects(filtered,{selected:object.id});save()
 }
 async function exportCSV(){
  if(!complete||exporting)return;
  const token=generation,rows=filtered;
  exporting=true;exportButton.disabled=true;cancelButton.disabled=false;
  const fields=["id","name","category","country","longitude","latitude","source","source_url","date","precision","status","observations","properties","geometry"];
  function cell(value){
   let text=value==null?"":typeof value==="object"?JSON.stringify(value):String(value);
   if(typeof value==="string"&&/^[=+\-@\t\r]/.test(text))text="'"+text;
   return '"'+text.replaceAll('"','""')+'"';
  }
  const parts=["\ufeff"+fields.join(",")+"\r\n"];
  try{
   for(let start=0;start<rows.length;start+=1024){
    const batch=rows.slice(start,start+1024);
    const lines=batch.map(o=>fields.map(k=>cell(k==="longitude"?o.coordinates?.[0]:k==="latitude"?o.coordinates?.[1]:o[k])).join(","));
    parts.push(new Blob([lines.join("\r\n")+"\r\n"]));
    if(start+batch.length<rows.length){
     exportNote.textContent="正在导出 "+(start+1)+"–"+(start+batch.length)+" / "+rows.length+"，可点击取消查询中止。";
     await pause();if(token!==generation)return;
    }
   }
   const url=URL.createObjectURL(new Blob(parts,{type:"text/csv;charset=utf-8"}));
   const a=element("a",null,document.body,{href:url,download:"map-platform-filtered.csv"});
   a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
   exportNote.textContent="已生成 "+rows.length+" 条。经纬度列为定位锚点，线面见 geometry。使用时请保留来源与许可。";
  }catch(error){exportNote.textContent="导出未完成。"+error.message}
  finally{if(token===generation){exporting=false;cancelButton.disabled=true;exportButton.disabled=!complete}}
 }
 let debounce;function applyPropertyFilters(){page=1;refresh()}search.oninput=()=>{supersede();cancelButton.disabled=false;complete=false;exportButton.disabled=true;status.textContent="等待搜索条件更新…";clearTimeout(debounce);page=1;debounce=setTimeout(refresh,180)};country.onchange=()=>{page=1;refresh()};for(const control of [positionFilter,recordYear,capacityMin,capacityMax,recordStatus])control.addEventListener(control===positionFilter?"change":"input",applyPropertyFilters);opacity.oninput=()=>{bridge.setObjects(filtered,{opacity:Number(opacity.value)/100});save()};
 bridge.onMapClick(point=>{if(!measuring&&!drawing)return false;if(!point||!point.every(Number.isFinite)||Math.abs(point[0])>180||Math.abs(point[1])>90){measureNote.textContent="此处无法转换为有效地理坐标，请点击地图内部。";return true}if(drawing){if(drawPoints.length>=2000){measureNote.textContent="最多支持 2000 个顶点，请完成绘制。";return true}drawPoints.push(point);bridge.setPolygon(drawPoints);measureNote.textContent=`已选 ${drawPoints.length} 个顶点。至少三个顶点后可完成绘制。`;return true}measurement.push(point);bridge.setMeasurement(measurement);if(measurement.length===2){const distance=spatial.distanceKm(...measurement);measureNote.textContent=`球面最短距离约 ${distance>=100?distance.toFixed(0):distance.toFixed(2)} km。端点 ${measurement.map(p=>p.map(n=>n.toFixed(4)).join(", ")).join(" → ")}。精度取决于点击位置与来源坐标。`;measuring=false;measureButton.setAttribute("aria-pressed","false")}else measureNote.textContent="已选第一个端点，请点击第二个端点。";return true});
 applyBase(!params.has("m")&&styles.preset?.metric);
 document.addEventListener("map-metric-change",()=>{if(styles.preset&&bridge.getMetric().m!==styles.preset.metric)clearPreset();save()});
 const center=(params.get("mapCenter")||"").split(",").map(Number),zoom=Number(params.get("mapZoom"));if(center.length===2&&center.every(Number.isFinite)&&zoom>=1)bridge.setView({center,zoom,projection:params.get("mapProjection")});bridge.onView(()=>{clearTimeout(viewTimer);viewTimer=setTimeout(save,200)});if(propertyFilterError)invalidate(propertyFilterError,false);else refresh();
})();
