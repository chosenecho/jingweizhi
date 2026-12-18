'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const layers = require('../web/shared/map-layers.js');

test('presets are unique and resolve to registered basemap resources',()=>{
  const ids=layers.presets.map(p=>p.id);
  assert.equal(ids.length,new Set(ids).size);
  for(const preset of layers.presets){
    const state=layers.settings(new URLSearchParams({preset:preset.id}),[]);
    assert.deepEqual([...state.enabled],preset.base);
    assert.equal(state.preset.metric,preset.metric);
  }
  const values={baseLayers:'local,invalid,local',layerOpacity:'{"local":-1,"labels":150,"城市":0}'};
  const state=layers.settings(new URLSearchParams(values),[{id:'城市'}]);
  assert.deepEqual([...state.enabled],['local']);
  assert.equal(state.opacity.local,90);
  assert.equal(state.opacity.labels,100);
  assert.equal(state.opacity.城市,0);
});

test('overlapping categories remain separately pickable with original anchors',()=>{
  const cells=Array.from({length:5},(_,i)=>({object:{id:i},count:1,members:[{id:i}],x:150,y:100}));
  const placed=layers.place(cells,300,200);
  assert.equal(placed.length,cells.length);
  for(const [i,a] of placed.entries()){
    assert.equal(a.ax,150);assert.equal(a.ay,100);
    for(const b of placed.slice(i+1))assert.ok(Math.hypot(a.x-b.x,a.y-b.y)>=a.radius+b.radius);
  }
  assert.equal(layers.scale(1).cell>layers.scale(8192).cell,true);
});

test('crowded clusters preserve member identity without obscuring controls',()=>{
  const cells=Array.from({length:15},(_,i)=>({count:2,members:[2*i,2*i+1],x:110,y:110}));
  const placed=layers.place(cells,260,220,[{x:0,y:0,width:65,height:220}]);
  assert.deepEqual(placed.flatMap(c=>c.members).sort((a,b)=>a-b),Array.from({length:30},(_,i)=>i));
  for(const hit of placed)assert.ok(hit.x-hit.radius>65);
});

test('display normalization preserves source polygon and reverses holes separately',()=>{
  const outer=[[0,0],[1,0],[1,1],[0,0]],hole=[[0.1,0.1],[0.3,0.2],[0.3,0.1],[0.1,0.1]];
  const g={type:'MultiPolygon',coordinates:[[outer,hole]]};
  const result=layers.polygonWinding(g,p=>p.coordinates[0]===outer?10:1);
  assert.deepEqual(result.coordinates,[[outer.slice().reverse(),hole.slice().reverse()]]);
  assert.equal(outer[1][0],1);
});
