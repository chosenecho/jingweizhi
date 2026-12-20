const {test}=require("node:test");
const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
const ctx={};
vm.runInNewContext(fs.readFileSync(require.resolve("../web/profile/profile-evidence.js"),"utf8"),ctx);
const report={records:{X:{2021:{tech:{},structure:[1,2]},2023:{trend:[[2021,2],[2022,3],[2023,4]],structure:[5,4]}}}};
test("overview only uses the selected year and country",()=>{
 assert.equal(ctx.findingRows(report,"X","2022").length,0);
 assert.equal(ctx.findingRows(report,"Y","latest").length,0);
 assert.equal(ctx.findingRows(report,"X","2021").length,2);
});
test("at most one finding of each type, each with its own date",()=>{
 const rows=ctx.findingRows(report,"X","latest");
 assert.equal(rows.length,3);
 assert.equal(rows.map(row=>row.year).join(","),"2021,2023,2023");
});
vm.runInNewContext(fs.readFileSync(require.resolve("../web/profile/profile-history.js"),"utf8"),ctx);
test("history graph breaks at missing years and series changes",()=>{
 Object.assign(ctx,{esc:String,plotNumber:String,ent:{X:["X"]}});
 const cells=[{p:{value:0}},{p:{value:2}},{},{p:{value:3}},{p:{value:4},breakBefore:true}];
 const chart=ctx.historyPlot([{id:"X",cells}],[2021,2022,2023,2024,2025],{label:"Test",unit:"%"});
 assert.equal(chart.match(/<circle /g).length,4);
 assert.equal(chart.match(/d="([ML0-9.,]+)"/)[1].replace(/[^ML]/g,""),"MLMM");
 assert.match(ctx.historyDescription({id:"X",cells:cells.map((c,i)=>({...c,year:2021+i}))},"%"),/未跨断点/);
});
