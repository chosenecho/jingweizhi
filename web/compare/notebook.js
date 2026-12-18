"use strict";
globalThis.studyNotebook=(()=>{
 const storageKey="jingweizhi.compare.notebook.v1";
 const name=$("studyName"),notes=$("studyNotes"),list=$("studyList");
 const status=$("studyStatus"),warning=$("studyWarning"),storage=$("studyStorage");
 const importer=$("studyImport");
 let studies=[],active=null,lastRaw=null,local=true;
 // Ordinary notebooks remain readable by the previous edition.
 const encode=items=>JSON.stringify({version:items.some(item=>item.urbanGroup)?4:items.some(item=>item.uisDrop)?3:items.some(item=>item.panel)?2:1,studies:items});
 const text=v=>typeof v==="string"&&v.trim().length>0;
 const record=(v,keys)=>v!==null&&typeof v==="object"&&!Array.isArray(v)&&
  Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k));
 const validKey=k=>text(k)&&known(strength.metrics,k)&&known(metrics,k);
 const ordered=(a,max,valid)=>Array.isArray(a)&&a.length>0&&a.length<=max&&
  new Set(a).size===a.length&&a.every(valid);
 function checkQuery({ids,metrics:keys,year,panel,focus,uisDrop,urbanGroup,urbanCut}){
  if(!ordered(ids,8,id=>text(id)&&known(ent,id)))return "请选择 1 至 8 个不重复的有效对象。";
  if(!ordered(keys,5,validKey))return "请检查指标，最多 5 项，不能重复或包含未知指标。";
  if(typeof year!=="string"||!/^\d{4}$/.test(year))return "请选择年份后再保存。";
  if(panel!==undefined||focus!==undefined){
   if(typeof panel!=="string"||!/^202[1-4]-202[2-5]$/.test(panel)||panel.slice(0,4)>=panel.slice(5)||
    keys.length<2||!keys.includes(focus))return "请检查跨年范围和均值指标。";
  }
  if((urbanGroup!==undefined||urbanCut!==undefined)&&!validUrbanStudy(keys,year,urbanGroup,urbanCut))return "请核对城市化观察的名单筛选和阈值。";
  if(uisDrop!==undefined&&(!panel||!cohort.validDrop(uisDrop,keys)))return "请核对 UIS 脚注筛选条件。";
  return "";
 }
 function validate(item,version=4){
  const fields=["id","name","notes","ids","year","metrics","sources"];
  if(version>=2&&item?.panel!==undefined)fields.push("panel","focus");
  if(version>=3&&item?.uisDrop!==undefined)fields.push("uisDrop");
  if(version>=4&&item?.urbanGroup!==undefined){
   fields.push("urbanGroup");
   if(item.urbanCut!==undefined)fields.push("urbanCut");
  }
  if(!record(item,fields)||
   !text(item.id)||!/^[a-zA-Z0-9_-]{1,128}$/.test(item.id)||
   !text(item.name)||item.name.length>name.maxLength||/[\r\n]/.test(item.name)||
   typeof item.notes!=="string"||item.notes.length>notes.maxLength||checkQuery(item)||
   !Array.isArray(item.sources)||item.sources.length!==item.metrics.length||
   !item.sources.every((s,i)=>record(s,["key","release","sha"])&&s.key===item.metrics[i]&&
    text(s.release)&&typeof s.sha==="string"&&/^[a-f0-9]{64}$/i.test(s.sha))){
   throw Error("研究内容、查询条件或来源记录无效");
  }
 }
 function decode(raw){
  const data=JSON.parse(raw);
  if(!record(data,["version","studies"])||![1,2,3,4].includes(data.version)||!Array.isArray(data.studies))throw Error("备份格式不匹配");
  const ids=new Set();
  for(const item of data.studies){
   validate(item,data.version);
   if(ids.has(item.id))throw Error("备份内编号重复");
   ids.add(item.id);
  }
  return data.studies;
 }
 function temporary(reason){
  local=false;
  storage.textContent="临时模式 · "+reason+"。此页后续更改仅在内存中保留，离开前请导出 JSON 备份。";
 }
 function read(){
  if(!local)return;
  let raw;
  try{raw=localStorage.getItem(storageKey)}
  catch{temporary("浏览器禁用了本地存储");return}
  if(raw===lastRaw)return;
  try{
   const items=raw===null?[]:decode(raw);
   if(active&&JSON.stringify(active)!==JSON.stringify(items.find(s=>s.id===active.id))){
    active=null;
    status.textContent="其他页面已更改这项研究。编辑框内容仍保留，请重新打开或另存。";
   }
   studies=items;
   lastRaw=raw;
  }catch{temporary("已有本地记录无法读取，已保留原记录")}
 }
 function commit(next,focus,message){
  if(local){
   try{
    if(localStorage.getItem(storageKey)!==lastRaw){
     read();draw();
     status.textContent="本地记录已变化，本次未写入。请检查列表后重试。";
     return;
    }
    const raw=encode(next);
    localStorage.setItem(storageKey,raw);
    lastRaw=raw;
   }catch{temporary("无法写入本地存储，可能已满或受限")}
  }
  studies=next;
  if(focus!==undefined)setEditor(focus);
  draw();
  status.textContent=message+(local?"":"（临时模式，请导出备份）");
 }
 function newId(){
  return Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,"0")).join("");
 }
 function query(){
  const {joint:more,...panel}=joint.params();
  return {ids:[...selected],year:yearIntent,metrics:[key,...(more===undefined?[]:more.split(","))],...panel};
 }
 function describe(q){
  const range=q.panel?" · 跨年 "+q.panel+" · 194 国范围内的均值对照 · "+strength.metrics[q.focus].label:"";
  const filter=q.uisDrop?" · 固定组排除 UIS "+cohort.describeDrop(q.uisDrop):"";
  const origin=q.urbanGroup?" · 城市化观察「"+urbanGroups[q.urbanGroup]+"」"+(q.urbanCut?" · 0.01 个百分点阈值":" · 原始差值"):"";
  return q.year+" 年 · "+q.ids.map(id=>ent[id][0]).join("、")+" · "+q.metrics.map(k=>strength.metrics[k].label).join("、")+range+filter+origin;
 }
 function source(k){
  return {key:k,release:metrics[k].release,sha:metrics[k].sha};
 }
 function changes(item){
  return item.sources.flatMap(old=>{
   const now=source(old.key);
   if(old.sha===now.sha&&old.release===now.release)return [];
   return [old.key+" 来源已变。保存时 "+old.release+"（"+old.sha+"），当前 "+now.release+"（"+now.sha+"）。"];
  });
 }
 function sync(){
  const q=query(),invalid=checkQuery(q);
  $("studyQuery").textContent=(active?"正在编辑「"+active.name+"」。":"")+(invalid||describe(q));
  $("studySave").disabled=!!invalid;
  $("studyUpdate").disabled=!active||!!invalid;
  const diff=active?changes(active):[];
  warning.hidden=!diff.length;
  warning.textContent=diff.length?diff.join("\n")+" 当前结果按新版计算，已保存的来源尚未修改。":"";
 }
 function setEditor(item){
  active=item;
  name.value=item?.name??"";
  notes.value=item?.notes??"";
 }
 function clear(){
  setEditor(null);status.textContent="";sync();
 }
 function save(update){
  const q=query(),invalid=checkQuery(q);
  if(invalid){status.textContent=invalid;return}
  if(!name.value.trim()){status.textContent="请填写研究名称。";name.focus();return}
  if(update&&!active)return;
  const item={id:update?active.id:newId(),name:name.value.trim(),notes:notes.value,...q,sources:q.metrics.map(source)};
  try{validate(item)}catch{status.textContent="无法保存，请检查名称、备注和来源信息。";return}
  if(update&&changes(active).length&&!confirm("保存时的来源与本站不同。更新将替换旧来源记录，是否继续？如需保留旧记录，请取消后保存为新研究。"))return;
  const next=update?studies.map(s=>s.id===active.id?item:s):[...studies,item];
  commit(next,item,update?"已更新研究。":"已保存新研究。");
 }
 function add(parent,tag,content){
  const node=document.createElement(tag);
  node.textContent=content;parent.append(node);return node;
 }
 function draw(){
  list.replaceChildren();
  $("studyExport").disabled=!studies.length;
  if(!studies.length)add(list,"li","还没有保存的研究。");
  for(const item of studies){
   const row=add(list,"li","");row.dataset.studyId=item.id;
   add(row,"h4",item.name);
   add(row,"p",describe(item));
   if(item.notes)add(row,"p",item.notes).className="study-notes";
   const details=add(row,"details","");
   add(details,"summary",changes(item).length?"来源已变 · 查看已保存版本":"查看已保存来源");
   for(const s of item.sources)add(details,"p",s.key+" · "+s.release+" · SHA-256 "+s.sha);
   const actions=add(row,"div","");actions.className="controls";
   for(const [action,label] of [["open","重开"],["edit","编辑"],["copy","复制"],["delete","删除"]]){
    const button=add(actions,"button",label);
    button.dataset.action=action;
    button.onclick=()=>act(item,action);
   }
  }
  sync();
 }
 function act(item,action){
  if(action==="delete"){
   if(confirm("确认删除研究「"+item.name+"」？"))commit(studies.filter(s=>s.id!==item.id),active?.id===item.id?null:undefined,"已删除研究。");
   return;
  }
  if(action==="copy"){
   const copy={...item,id:newId(),name:"副本 · "+item.name.slice(0,name.maxLength-5)};
   commit([...studies,copy],undefined,"已复制研究，保留原来源版本。");
   return;
  }
  setEditor(item);
  const [m,...rest]=item.metrics;
  $("compareSearchInput").value="";
  restoreComparison(new URLSearchParams({ids:item.ids.join(","),m,y:item.year,...(rest.length?{joint:rest.join(",")}:{}),
   ...(item.panel?{panel:item.panel,focus:item.focus}:{}),...(item.uisDrop?{uisDrop:item.uisDrop}:{}),
   ...(item.urbanGroup?{urbanGroup:item.urbanGroup}:{}),...(item.urbanCut?{urbanCut:item.urbanCut}:{})}));
  status.textContent="已重开「"+item.name+"」。"+(changes(item).length?"来源已变，请核对版本。":"");
  if(action==="edit")name.focus();
  else (changes(item).length?warning:$(item.panel?"cohortPanel":rest.length?"jointPanel":"barNote")).scrollIntoView({block:"start"});
 }
 $("studySave").onclick=()=>save(false);
 $("studyUpdate").onclick=()=>save(true);
 $("studyNew").onclick=clear;
 $("studyExport").onclick=()=>{
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([encode(studies)],{type:"application/json;charset=utf-8"}));
  link.download="jingweizhi-studies.json";
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),5000);
  status.textContent="已请求导出 "+studies.length+" 项研究。";
 };
 importer.onchange=async()=>{
  const file=importer.files[0];
  if(!file)return;
  importer.disabled=true;
  try{
   const incoming=decode(new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer()));
   const existing=new Set(studies.map(s=>s.id));
   const fresh=incoming.filter(s=>!existing.has(s.id));
   const message="导入 "+fresh.length+" 项，跳过重复编号 "+(incoming.length-fresh.length)+" 项。";
   if(fresh.length)commit([...studies,...fresh],undefined,message);
   else status.textContent=message;
  }catch{status.textContent="导入失败，整批未导入。请检查 JSON 版本、指标、来源和重复编号。"}
  finally{importer.value="";importer.disabled=false}
 };
 storage.textContent="仅保存在此浏览器的本地存储中。";
 read();draw();
 window.addEventListener("storage",event=>{
  if(local&&(event.key===storageKey||event.key===null)){read();draw()}
 });
 window.addEventListener("pageshow",event=>{if(event.persisted){read();draw()}});
 return {sync,clear};
})();
