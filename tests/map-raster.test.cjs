const assert=require('node:assert/strict');const r=require('../web/shared/map-raster-ui.js'),s=require('../web/shared/map-spatial.js');
const t={width:2,height:2,west:0,north:60,dx:1,dy:-30,values:[1,2,3,null]},q={type:'bounds',bounds:[0,0,2,60]};
assert.deepEqual(r.summarize([t],q,'population_per_cell',s),{selected:4,valid:3,missing:1,value:6});const a=Math.sin(Math.PI/3)-.5,b=.5;assert.ok(Math.abs(r.summarize([t],q,'elevation',s).value-(3*a+3*b)/(2*a+b))<1e-12);
assert.equal(r.summarize([t],{type:'bounds',bounds:[10,0,11,1]},'elevation',s).value,null);
const hole={type:'polygon',rings:[[[0,0],[2,0],[2,60],[0,60]],[[.1,31],[.9,31],[.9,59],[.1,59]]]};assert.equal(r.summarize([t],hole,'population_per_cell',s).value,5);
assert.equal(r.intersects([170,0,179,5],[175,-5,-175,10]),true);assert.throws(()=>r.queryBounds({type:'radius'}));assert.throws(()=>r.queryBounds({type:'bounds',bounds:[0,20,10,0]}));assert.equal(r.queryState('?spatial=%7B%22type%22%3A%22bounds%22%2C%22bounds%22%3A%5B0%2C0%2C1%2C1%5D%7D').type,'bounds');
assert.equal(r.resolutionText([1/120,1/120]),'30 × 30 角秒');
assert.equal(r.resolutionText([1/12,1/12]),'5 × 5 角分');
assert.deepEqual(r.summarize([{...t,values:[null,null,null,null]}],q,'population_per_cell',s),{selected:4,valid:0,missing:4,value:null});
assert.equal(r.summarize([{...t,values:[null,0,null,null]}],q,'population_per_cell',s).value,0);
const multi={type:'multipolygon',polygons:[[[[0,0],[1,0],[1,60],[0,60]]],[[[1,0],[2,0],[2,60],[1,60]]]]};
assert.equal(r.queryState('?spatial='+encodeURIComponent(JSON.stringify(multi))).type,'multipolygon');
assert.deepEqual(r.queryBounds(multi),[0,0,2,60]);
assert.deepEqual(r.summarize([t],multi,'population_per_cell',s),r.summarize([t],q,'population_per_cell',s));
const dateLine={type:'multipolygon',polygons:[[[[170,0],[179,0],[179,10],[170,10]]],[[[-179,0],[-170,0],[-170,10],[-179,10]]]]};
assert.deepEqual(r.queryBounds(dateLine),[-180,0,180,10]);
console.log('map raster tests passed');
(async()=>{
 for(const quantity of ['elevation','population_per_cell'])for(const query of [q,hole]){
  let yields=0;
  const actual=await r.summarizeAsync([t,t],query,quantity,s,{batchSize:1,yieldTask:async()=>{yields++}});
  assert.deepEqual(actual,r.summarize([t,t],query,quantity,s));assert.equal(yields,8);
 }
 const cancel=new AbortController();let yielded=0;
 await assert.rejects(r.summarizeAsync([t],q,'elevation',s,{signal:cancel.signal,batchSize:1,yieldTask:async()=>{yielded++;cancel.abort()}}),{name:'AbortError'});
 assert.equal(yielded,1);
 let active=0,max=0;
 const loaded=await r.loadChunks([0,1,2,3,4,5,6],async n=>{active++;max=Math.max(max,active);await new Promise(resolve=>setTimeout(resolve,(7-n)*2));active--;return n*2},{concurrency:3});
 assert.equal(max,3);assert.deepEqual(loaded,[0,2,4,6,8,10,12]);
 const stop=new AbortController();let starts=0;
 await assert.rejects(r.loadChunks([0,1,2,3],async n=>{starts++;stop.abort();return n},{signal:stop.signal,concurrency:1}),{name:'AbortError'});
 assert.equal(starts,1);
 console.log('map raster async tests passed');
})().catch(e=>{console.error(e);process.exitCode=1});
