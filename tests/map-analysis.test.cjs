'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const analysis = require('../web/shared/map-analysis.js');
const spatial = require('../web/shared/map-spatial.js');

test('snapshots deduplicate IDs and distinguish missing geometry', () => {
  const a = analysis.snapshot([{id:'one', category:'airport', coordinates:[0,0]},
    {id:'one', category:'airport', coordinates:[0,0]}, {id:'two', category:'port', coordinates:null}], 'A', 'all', spatial);
  assert.equal(a.count, 2);
  assert.equal(a.located, 1);
  assert.equal(a.missing, 1);
  assert.deepEqual(a.categories, {airport:1, port:1});
  const b = analysis.snapshot([{id:'two', category:'port', coordinates:null},
    {id:'three', category:'port', coordinates:[1,1]}], 'B', 'port', spatial);
  assert.deepEqual(analysis.compare(a,b), {both:1, onlyA:1, onlyB:1});
});

test('empty and invalid comparisons are handled', () => {
  const empty = analysis.snapshot([], 'A', 'empty', spatial);
  assert.deepEqual(analysis.compare(empty, empty), {both:0, onlyA:0, onlyB:0});
  assert.throws(() => analysis.compare(empty, null), TypeError);
  assert.throws(() => analysis.snapshot([{coordinates:null}], 'A', '', spatial), TypeError);
});

const observed = (id,value,unit='MW',date='2020',category='能源设施') => ({id,category,coordinates:null,
  observations:[{key:'power_capacity',value,unit,date,source_date:'historical source'}]});

test('observation sums preserve units, dates, categories and zero values', () => {
  const data=[observed('a',10),observed('b',0),{id:'missing',category:'能源设施',coordinates:null},
    observed('c',3,'GW'),observed('d',4,'MW','2021'),observed('e',5,'MW','2020','其他')];
  const result=analysis.snapshot(data,'A','',spatial);
  assert.equal(result.count,6);
  assert.equal(result.observationGroups.length,4);
  const group=result.observationGroups.find(g=>g.category==='能源设施' && g.unit==='MW' && g.date==='2020');
  assert.equal(group.sum,10);assert.equal(group.withValue,2);assert.equal(group.missing,3);assert.equal(group.recordCount,5);
  assert.equal(analysis.comparable([observed('a',10),observed('b',20)],'power_capacity').comparable,true);
  assert.equal(analysis.comparable(data,'power_capacity').comparable,false);
});

test('unknown observation years never imply same-period comparability', () => {
  const data=[observed('a',10,'MW',null),observed('b',20,'MW',null)];
  const result=analysis.comparable(data,'power_capacity');
  assert.equal(result.comparable,false);assert.equal(result.groups.length,2);
  assert.deepEqual(result.groups.map(g=>g.sum).sort((a,b)=>a-b),[10,20]);
  assert.ok(result.groups.every(g=>g.date===null && g.withValue===1 && g.missing===1));
});

test('duplicates, invalid values and absent observations do not inflate sums', () => {
  const a=observed('a',2);a.observations.push({...a.observations[0]});
  const data=[a,a,observed('bad',NaN),observed('negative',-1),{id:'absent',category:'能源设施'}];
  const group=analysis.observationGroups(data)[0];
  assert.equal(group.sum,2);assert.equal(group.withValue,1);assert.equal(group.missing,3);
  assert.deepEqual(analysis.observationGroups([], 'power_capacity'),[]);
});

test('bounded snapshots count omitted groups once and finish retained sums', () => {
  const rows = Array.from({length:20}, (_,i) => observed(`plant-${i}`,i,'MW',String(2000+i)));
  const undated = observed('unknown',100,'MW',null);
  undated.observations.push({...undated.observations[0]});
  rows.push(undated, observed('a',20), observed('b',40), observed('late',7,'MW','2000'));
  const saved = analysis.snapshot(rows,'A','',spatial);
  assert.equal(saved.observationGroups.length,20);
  assert.equal(saved.omittedObservationGroups,2);
  const full = analysis.comparable(rows,'power_capacity');
  assert.equal(full.groups.length,22);
  assert.deepEqual(saved.observationGroups,full.groups.filter(g => g.date && g.date < '2020'));
  assert.equal(saved.observationGroups.find(g=>g.date==='2000').sum,7);
});

test('fast comparison checks every object and all matching periods', () => {
  const a = observed('a',0), b = observed('b',2);
  const mixed = observed('mixed',1);
  mixed.observations.push({...mixed.observations[0],date:'2019'});
  for (const rows of [[],[a,a],[a,b],[a,b,mixed],[a,b,observed('b',4,'MW',null)],
    [a,b,observed('c',1,'GW')],[a,b,observed('c',4,'MW','2020','其他')],
    [a,b,observed('c',NaN)],[a,b,{id:'missing'}]]) {
    assert.equal(analysis.isComparable(rows,'power_capacity'),analysis.comparable(rows,'power_capacity').comparable);
  }
});

test('30,000 undated power plants have bounded snapshot details', t => {
  const rows = Array.from({length:30000}, (_,i) => observed(`plant-${i}`,i,'MW',null));
  const start = performance.now();
  const saved = analysis.snapshot(rows,'A','',spatial);
  assert.equal(analysis.isComparable(rows,'power_capacity'),false);
  const elapsed = performance.now() - start;
  t.diagnostic(`snapshot and comparability check: ${elapsed.toFixed(1)} ms`);
  assert.ok(elapsed < 3000);
  assert.equal(saved.ids.length,30000);
  assert.equal(saved.observationGroups.length,20);
  assert.equal(saved.omittedObservationGroups,29980);
  for (const group of saved.observationGroups) {
    assert.equal(group.withValue,1);
    assert.equal(group.missing,29999);
    assert.equal(group.sum,Number(group.ids[0].split('-')[1]));
  }
});

test('duplicate sources preserve non-conflicting values and abstain on conflicting measurements',()=>{
  const a=observed('a',9),b=observed('b',2);
  assert.equal(analysis.observationGroups([a,b,{...b,observations:[]}])[0].sum,11);
  const rows=[a,b,observed('a',11)];
  for(const data of [rows,rows.slice().reverse()]) {
    const group=analysis.observationGroups(data)[0];
    assert.equal(group.sum,2);
    assert.equal(group.missing,1);
    assert.equal(analysis.isComparable(data,'power_capacity'),false);
  }
});

test('snapshot separates approximation, dates, unavailable geometry and source duplicates',()=>{
  const a={id:'a',precision:'城市级',coordinates:[1,2],date:'2024'};
  const b={id:'b',precision:'测绘',geometry:{type:'LineString',coordinates:[[1,1],[2,2]]}};
  const result=analysis.snapshot([a,b,a,{id:'c'}],'A','',spatial);
  assert.deepEqual(result.precisions,{'城市级':1,'测绘':1,'未注明':1});
  assert.deepEqual(result.dates,{'2024':1,'未注明':2});
  assert.deepEqual(result.geometryTypes,{Point:1,LineString:1,'无几何':1});
});
