"use strict";
// Keep the published order, competition ranks and chosen years. No selection rules run here.
const STRENGTH_DATA=(()=>{
 const {version,notes,data}=STRENGTH_INDEX;
 if(version!==1)throw new Error("指标索引版本不兼容");
 for(const item of data.extra){
  for(const row of item.values){
   const note=notes[row[3]];
   if(typeof note!=="string")throw new Error("扩展脚注索引无效");
   row[3]=note;
  }
 }
 // catalog.js registers extension series before the first point is read.
 function lazy(target,field,read){
  Object.defineProperty(target,field,{enumerable:true,configurable:true,get(){
   const value=read();
   Object.defineProperty(target,field,{enumerable:true,value});
   return value;
  }});
 }
 for(const [key,m] of Object.entries(data.metrics)){
  const years=m.latest;
  function point(id,year){
   const value=WORLD_DATA.obs[id]?.[key]?.[year];
   if(!Number.isFinite(value))throw new Error(`缺少索引引用的原始观测 ${id}/${key}/${year}`);
   return {year,value,flag:WORLD_DATA.flags[id]?.[key]?.[year]||""};
  }
  lazy(m,"latest",()=>Object.fromEntries(Object.entries(years).map(([id,year])=>[id,point(id,year)])));
  for(const [mode,rows] of Object.entries(m.rankings)){
   lazy(m.rankings,mode,()=>rows.map(([id,rank])=>{
    const year=mode==="latest"?years[id]:Number(mode);
    return {id,...point(id,year),rank};
   }));
  }
 }
 return data;
})();
