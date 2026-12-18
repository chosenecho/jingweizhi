'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const spatial = require('../web/shared/map-spatial.js');

test('rectangular shard exclusion preserves boundaries, old snapshots and both dateline spellings', () => {
  const hit = spatial.intersectsChunk;
  const crossing = [170,-10,-170,10];
  assert.equal(hit(undefined,crossing),true);
  assert.equal(hit(null,crossing),false);
  assert.equal(hit([-10,0,10,1],crossing),false);
  assert.equal(hit([170,11,179,15],crossing),false);
  for (const x of [-180,-170,170,180]) assert.ok(hit([x,10,x,10],crossing));
  for (const x of [-180,180]) assert.ok(hit([x,0,x,0],[-x,0,-x,0]));
  assert.ok(hit([-179,-20,179,20],[-1,-1,1,1]));
});

test('compiled polygons preserve wrapping, holes and boundary semantics', () => {
  const rings=[[[170,-10],[-170,-10],[-170,10],[170,10]],
    [[175,-5],[-175,-5],[-175,5],[175,5]]];
  const contains=spatial.compilePolygon(rings);
  for(const point of [[180,8],[180,0],[175,0],[0,0],[-170,3]])
    assert.equal(contains(point),spatial.pointInPolygon(point,rings));
  assert.throws(()=>contains([NaN,0]),TypeError);
});

test('browser global and CommonJS expose the same dependency-free API', () => {
  const context = vm.createContext({});
  vm.runInContext(fs.readFileSync(require.resolve('../web/shared/map-spatial.js'), 'utf8'), context);
  assert.equal(context.MapSpatial.distanceKm([0, 0], [0, 0]), 0);
  assert.equal(globalThis.MapSpatial, spatial);
});

test('great-circle distances agree with independent known values', () => {
  assert.equal(spatial.distanceKm([0, 0], [0, 0]), 0);
  assert.ok(Math.abs(spatial.distanceKm([0, 0], [1, 0]) - 111.19508) < 0.00001);
  assert.ok(Math.abs(spatial.distanceKm([179, 0], [-179, 0]) - 222.39016) < 0.0001);
  assert.ok(Math.abs(spatial.distanceKm([0, 0], [180, 0]) - 20015.11444) < 0.0001);
  assert.ok(Math.abs(spatial.distanceKm([-0.1278, 51.5074], [2.3522, 48.8566]) - 343.557) < 0.01);
  assert.ok(spatial.distanceKm([0, 89], [90, 89]) < 158);
});

test('bounds include edges, zero coordinates and both spellings of date line', () => {
  assert.equal(spatial.inBounds([0, 0], [0, 0, 10, 10]), true);
  for (const p of [[179, 0], [-179, 0], [180, 10], [-180, -10]]) {
    assert.equal(spatial.inBounds(p, [170, -10, -170, 10]), true);
  }
  assert.equal(spatial.inBounds([0, 0], [170, -10, -170, 10]), false);
  assert.equal(spatial.inBounds([-180, 0], [170, -1, 180, 1]), true);
  assert.equal(spatial.inBounds([10, 11], [-180, -10, 180, 10]), false);
});

test('queries preserve original records and exclude only missing coordinates', () => {
  const objects = [{ id: 'a', coordinates: [0, 0] }, { id: 'a', coordinates: [0, 0] }, { id: 'b', coordinates: null }, { id: 'c' }];
  const result = spatial.queryBounds(objects, [-1, -1, 1, 1]);
  assert.deepEqual(result, objects.slice(0, 2));
  assert.equal(result[0], objects[0]);
  assert.deepEqual(spatial.withinRadius(objects, [0, 0], 0), objects.slice(0, 2));
  assert.equal(spatial.withinRadius([{ coordinates: [1, 0] }], [0, 0], 100).length, 0);
  assert.equal(spatial.withinRadius([{ coordinates: [-179, 0] }], [179, 0], 223).length, 1);
  assert.equal(spatial.withinRadius([{ coordinates: [1, 0] }], [0, 0], spatial.distanceKm([0, 0], [1, 0])).length, 1);
});

const polygon = [ [[0, 0], [10, 0], [10, 10], [0, 10]], [[2, 2], [4, 2], [4, 4], [2, 4], [2, 2]] ];
test('polygon holes and all boundaries have explicit inclusive semantics', () => {
  for (const p of [[0, 0], [10, 5], [1, 1], [2, 3], [4, 4]]) assert.equal(spatial.pointInPolygon(p, polygon), true);
  for (const p of [[3, 3], [11, 5], [-1, -1]]) assert.equal(spatial.pointInPolygon(p, polygon), false);
  assert.equal(spatial.queryPolygon([{ coordinates: [1, 1] }, { coordinates: [3, 3] }, {}], polygon).length, 1);
  assert.equal(spatial.pointInPolygon([1, 1], polygon.map(r => [...r].reverse())), true);
});

test('polygons crossing date line include the narrow wrapped region', () => {
  const rings = [[[170, -10], [-170, -10], [-170, 10], [170, 10]], [[178, -2], [-178, -2], [-178, 2], [178, 2]]];
  assert.equal(spatial.pointInPolygon([175, 0], rings), true);
  assert.equal(spatial.pointInPolygon([-175, 0], rings), true);
  assert.equal(spatial.pointInPolygon([180, 5], rings), true);
  assert.equal(spatial.pointInPolygon([-180, 0], rings), false);
  assert.equal(spatial.pointInPolygon([0, 0], rings), false);
});

test('summary separates unique IDs, source rows, missing coordinates and labels', () => {
  const objects = [
    { id: 'a', category: 'port', country: 'A', coordinates: [0, 0] },
    { id: 'a', category: 'port', country: 'B' },
    { id: 'b', category: '__proto__', country: 'A', coordinates: null }
  ];
  assert.deepEqual(spatial.summarize(objects), {
    count: 2, recordCount: 3, locatedCount: 1, missingCoordinatesCount: 1,
    categories: Object.fromEntries([['port', 1], ['__proto__', 1]]), countries: { A: 2, B: 1 }
  });
  assert.equal(spatial.summarize([]).count, 0);
  assert.throws(() => spatial.summarize([{}]), /stable/);
});

test('malformed finite ranges and missing query geometry fail explicitly', () => {
  for (const p of [[NaN, 0], [Infinity, 0], [181, 0], [0, -91], ['0', 0], [0], null]) {
    assert.throws(() => spatial.distanceKm(p, [0, 0]));
  }
  for (const bounds of [[0, 10, 1, -10], [-181, 0, 1, 1], [0, 0, Infinity, 1], []]) {
    assert.throws(() => spatial.queryBounds([], bounds));
  }
  assert.throws(() => spatial.queryBounds([{ coordinates: [] }], [-1, -1, 1, 1]));
  assert.throws(() => spatial.withinRadius([], [0, 0], -1));
  assert.throws(() => spatial.withinRadius([], [0, 0], NaN));
  assert.throws(() => spatial.queryPolygon([], []));
  assert.throws(() => spatial.pointInPolygon([0, 0], [[[0, 0], [1, 1], [2, 2]]]));
  assert.throws(() => spatial.pointInPolygon([0, 90], [[[-120, 80], [0, 80], [120, 80]]]), /pole/);
});

const rectangle = (w,s,e,n) => [[w,s],[e,s],[e,n],[w,n]];
const wrapped = [rectangle(170,75,-170,85), rectangle(-176,78,176,82)];
const island = [rectangle(179,79,-179,81)];
const area = spatial.queryAreaKm2;
const r = 6371.0088, rad = Math.PI / 180;
const zone = (width,s,n) => width * rad * r*r * (Math.sin(n*rad) - Math.sin(s*rad));
function near(actual, expected) {
  assert.ok(Math.abs(actual-expected) <= 1e-10 * Math.max(1,expected), `${actual} vs ${expected}`);
}

test('multipolygon combines inclusive boundaries and holes without duplicating rows', () => {
  const parts = [wrapped, island, polygon, polygon];
  const contains = spatial.compileMultiPolygon(parts);
  const hits = [[1,1],[2,3],[-180,80],[180,80],[176,80],[-170,85],[179,81]];
  const misses = [[178,80],[3,3],[0,80]];
  for (const point of hits) assert.equal(contains(point), true);
  for (const point of misses) assert.equal(contains(point), false);
  const rows = [...hits,...misses].map(coordinates => ({coordinates}));
  assert.deepEqual(spatial.queryMultiPolygon([...rows, {}],parts), rows.slice(0,hits.length));
  assert.throws(() => contains([0,91]));
});

test('high latitude wrapped areas agree with analytic zones including an island in a hole', () => {
  const expected = zone(20,75,85) - zone(8,78,82);
  near(area({type:'bounds',bounds:[170,75,-170,85]}),zone(20,75,85));
  near(area({type:'polygon',rings:wrapped}), expected);
  near(area({type:'polygon',rings:wrapped.map(ring => [...ring,ring[0]].reverse())}),expected);
  near(area({type:'multipolygon',polygons:[island,wrapped]}),expected + zone(2,79,81));
  // Integrate cos(latitude) times the longitude width (π/3 - latitude).
  near(area({type:'polygon',rings:[[[0,0],[60,0],[0,60]]]}),r*r/2);
});

test('world, hemisphere and zero-area radius and bounds', () => {
  const cap = radiusKm => area({type:'radius',center:[0,90],radiusKm});
  const world = 4*Math.PI*r*r;
  near(area({type:'bounds',bounds:[-180,-90,180,90]}),world);
  near(area({type:'bounds',bounds:[180,-90,-180,90]}),0);
  near(cap(0),0);
  near(cap(Math.PI*r/2),world/2);
  near(cap(4*Math.PI*r),world);
  assert.throws(() => cap(-1));
  assert.throws(() => area({type:'unknown'}));
});

test('invalid rings and holes fail explicitly, area refuses overlapping or touching parts', () => {
  for (const rings of [
    [[[-120,80],[0,80],[120,80]]], [rectangle(0,80,20,90)],
    [[[0,0],[5,5],[0,4],[3,0]]],
    [polygon[0],rectangle(12,1,13,2)], [polygon[0],rectangle(1,1,12,2)],
    [polygon[0],rectangle(0,1,2,3)], [...polygon,rectangle(3,3,5,5)],
    [...polygon,rectangle(2.5,2.5,3,3)], [wrapped[0],rectangle(-179,78,-169,82)]
  ]) {
    assert.throws(() => area({type:'polygon',rings}),RangeError);
    assert.throws(() => spatial.compileMultiPolygon([rings]),RangeError);
  }
  for (const part of [polygon,[rectangle(10,5,11,6)],[rectangle(9,5,11,6)]]) {
    assert.throws(() => area({type:'multipolygon',polygons:[polygon,part]}), /disjoint/);
  }
});

test('vertex budget includes all parts and holes', () => {
  const polygons = Array(500).fill([polygon[0]]);
  assert.equal(spatial.compileMultiPolygon(polygons)([1,1]),true);
  polygons[0] = polygon;
  assert.throws(() => spatial.compileMultiPolygon(polygons),/2000/);
  assert.throws(() => area({type:'multipolygon',polygons}),/2000/);
  assert.throws(() => area({type:'polygon',rings:[Array(2001).fill([0,0])]}),/2000/);
});

const vector = (type,coordinates,pole) => ({geometry:{type,coordinates,pole},coordinates:[-33,-22]});
const line = coordinates=>vector('LineString',coordinates);
const face = (...rings)=>vector('Polygon',rings);
const relations = (q,object)=>['intersects','within'].map(relation=>spatial.compileQuery({...q,relation})(object));
const outside=[false,false], partial=[true,false], covered=[true,true];

test('line and surface relations test real boundaries and interiors, ignoring label anchors',()=>{
  const q={type:'polygon',rings:polygon};
  assert.deepEqual(relations(q,line([[-1,3],[11,3]])),partial);
  assert.deepEqual(relations(q,line([[1,3],[5,3]])),partial);
  assert.deepEqual(relations(q,line([[2,2],[4,2]])),covered);
  assert.deepEqual(relations(q,line([[2.1,3],[3.9,3]])),outside);
  assert.deepEqual(relations(q,line([[0,0],[-1,-1]])),partial);
  assert.deepEqual(relations(q,face(rectangle(1,1,6,6))),partial);
  assert.deepEqual(relations(q,face(rectangle(-1,-1,11,11))),partial);
  assert.deepEqual(relations(q,face(rectangle(2.1,2.1,3.9,3.9))),outside);
  assert.deepEqual(relations(q,face(...polygon)),covered);
  assert.deepEqual(relations(q,face(...polygon.map(r=>r.slice().reverse()))),covered);
  assert.deepEqual(relations(q,face(rectangle(0,0,8,8),rectangle(1,1,5,5))),covered);
  assert.deepEqual(relations(q,face(rectangle(-5,-5,15,15),rectangle(-2,-2,12,12))),outside);
  assert.deepEqual(relations(q,vector('MultiLineString',[[[1,0],[1,8]],[[2.1,3],[3.9,3]]])),partial);
  assert.deepEqual(relations(q,vector('MultiPolygon',[[rectangle(-5,-5,-2,-2)],[rectangle(5,5,6,6)]])),partial);
  assert.throws(()=>spatial.compileQuery({...q,relation:'nearly'}));
  assert.throws(()=>spatial.compileQuery(q)(vector('Unknown',[])));
  assert.equal(spatial.summarize([{id:'a',geometry:line([[1,1],[2,2]]).geometry}]).locatedCount,1);
});

test('crossing the date line and crossing a gap between multipolygon components',()=>{
  const q={type:'multipolygon',polygons:[wrapped,island]};
  assert.deepEqual(relations(q,line([[174,80],[-174,80]])),partial);
  assert.deepEqual(relations(q,line([[179,80],[-179,80]])),covered);
  assert.deepEqual(relations(q,face(rectangle(177,79,-177,81))),partial);
  assert.deepEqual(relations(q,face(rectangle(178,76,-178,77))),covered);
  assert.deepEqual(relations({type:'bounds',bounds:[170,-10,-170,10]},line([[179,2],[-179,2]])),covered);
  assert.deepEqual(relations({type:'bounds',bounds:[-170,-10,170,10]},line([[179,2],[-179,2]])),outside);
  assert.deepEqual(relations({type:'bounds',bounds:[-180,-90,180,90]},face(rectangle(170,10,-170,22))),covered);
  assert.deepEqual(relations({type:'bounds',bounds:[0,0,0,0]},line([[-1,-1],[1,1]])),partial);
  assert.deepEqual(relations({type:'bounds',bounds:[0,0,0,0]},face(rectangle(-1,-1,1,1))),partial);
});

const capRing=latitude=>[[-135,latitude],[-45,latitude],[45,latitude],[135,latitude]];
test('explicit polar interior covers either orientation, both poles, polar holes and strips',()=>{
  for(const pole of ['north','south']) {
    const k=pole==='north'?1:-1;
    for(const ring of [capRing(k*80),capRing(k*80).reverse()]) {
      const q={type:'polygon',pole,rings:[ring]};
      near(area(q),zone(360,80,90));
      for(const lon of [-180,-135,0,42,180]) {
        assert.deepEqual(relations(q,{coordinates:[lon,k*90]}),covered);
        assert.deepEqual(relations(q,{coordinates:[lon,k*80]}),covered);
        assert.deepEqual(relations(q,{coordinates:[lon,k*79]}),outside);
        assert.deepEqual(relations(q,{coordinates:[lon,-k*90]}),outside);
      }
      assert.deepEqual(relations(q,line([[135,k*81],[-135,k*81]])),covered);
      const band={...q,rings:[ring,capRing(k*85)]};
      near(area(band),zone(360,80,85));
      assert.deepEqual(relations(band,{coordinates:[0,90*k]}),outside);
      assert.deepEqual(relations(band,{coordinates:[0,85*k]}),covered);
      assert.deepEqual(relations(band,vector('Polygon',[capRing(k*81)],pole)),partial);
      near(area({...q,pole:k===1?'south':'north'}),zone(360,-90,80));
    }
  }
  assert.throws(()=>area({type:'polygon',rings:[capRing(80)]}),/pole/);
  assert.throws(()=>area({type:'polygon',pole:'north',rings:[capRing(80),capRing(60)]}),/hole/);
});

test('radius checks edge extrema, tangencies, antipodal exclusions and a circle inside a face',()=>{
  const q={type:'radius',center:[0,0],radiusKm:spatial.distanceKm([0,0],[0,1])};
  assert.deepEqual(relations(q,line([[-2,1],[2,1]])),partial);
  assert.deepEqual(relations(q,line([[-2,1.000001],[2,1.000001]])),outside);
  assert.deepEqual(relations(q,line([[-4,-2],[4,2]])),partial);
  assert.deepEqual(relations(q,line([[-1,0],[1,0]])),covered);
  assert.deepEqual(relations(q,face(rectangle(-3,-3,3,3))),partial);
  assert.deepEqual(relations(q,face(rectangle(-3,-3,3,3),rectangle(-2,-2,2,2))),outside);
  assert.deepEqual(relations({...q,radiusKm:0},line([[-2,-1],[3,1.5]])),partial);
  const big={...q,radiusKm:Math.PI*r-q.radiusKm};
  assert.deepEqual(relations(big,face(rectangle(178,-2,-178,2))),partial);
  assert.deepEqual(relations(big,line([[178,0],[-178,0]])),partial);
  assert.deepEqual(relations(big,line([[178,1],[-178,1]])),covered);
});

test('asynchronous query preserves identities, cancellation cannot return partial rows',async()=>{
  const q={type:'bounds',bounds:[0,0,10,10]};
  const rows=[line([[-1,1],[12,1]]),{coordinates:[11,5]},face(rectangle(1,1,2,2))];
  const output=await spatial.queryAsync(rows,q,{batchSize:1});
  assert.deepEqual(output,[rows[0],rows[2]]);
  assert.equal(output[0],rows[0]);
  const controller=new AbortController();
  await assert.rejects(spatial.queryAsync(rows,q,{batchSize:1,signal:controller.signal,
    onProgress:n=>{assert.equal(n,1);controller.abort();}}),{name:'AbortError'});
  await assert.rejects(spatial.queryAsync(rows,q,{signal:controller.signal}),{name:'AbortError'});
  await assert.rejects(spatial.queryAsync(rows,q,{batchSize:0}),/batch/);
});

test('raster sampling uses the same polar and circle predicates as vector points',()=>{
  const raster=require('../web/shared/map-raster-ui.js');
  const tiles=[{width:4,height:2,north:90,west:-180,dx:90,dy:-10,values:[1,2,3,null,4,5,6,7]}];
  for(const query of [{type:'polygon',pole:'north',rings:[capRing(80)]},
    {type:'radius',center:[0,90],radiusKm:1112}]) {
    assert.equal(raster.queryBounds(query)[3],90);
    assert.deepEqual(raster.summarize(tiles,query,'population_per_cell',spatial),
      {selected:4,valid:3,missing:1,value:6});
  }
  const b=raster.queryBounds({type:'radius',center:[179.9,1],radiusKm:100});
  assert.ok(b[0]>b[2]);
});

test('a polygon identical to a hole shares the boundary only',()=>{
  assert.deepEqual(relations({type:'polygon',rings:polygon},face(polygon[1])),partial);
});

test('public rectangular queries and compiled predicates both ignore vector label anchors',()=>{
  const rows=[line([[-2,0],[2,0]]),face(rectangle(-2,-2,2,2)),{coordinates:[0,0]},
    {...face(rectangle(10,10,15,15)),coordinates:[0,0]}];
  const bounds=[-1,-1,1,1];
  const matches=spatial.compileQuery({type:'bounds',bounds});
  assert.deepEqual(rows.filter(matches),rows.slice(0,3));
  assert.deepEqual(spatial.queryBounds(rows,bounds),rows.filter(matches));
});

test('Worker startup failures preserve results and support cancellation inside a single geometry',async()=>{
  for(const mode of ['constructor','csp']) {
    let terminated=0;
    class BlockedWorker {
      constructor(){
        if(mode==='constructor') throw new Error('SecurityError');
        queueMicrotask(()=>this.onerror({message:'blocked by CSP'}));
      }
      terminate(){terminated++;}
    }
    const ctx=vm.createContext({Worker:BlockedWorker,Blob,URL,setTimeout,queueMicrotask});
    vm.runInContext(fs.readFileSync(require.resolve('../web/shared/map-spatial.js'),'utf8'),ctx);
    const q={type:'bounds',bounds:[0,0,10,10],relation:'within'};
    const small=[line([[1,1],[3,2]]),line([[-1,2],[3,2]]),face(rectangle(1,1,2,2))];
    assert.deepEqual(Array.from(await ctx.MapSpatial.queryAsync(small,q)),[small[0],small[2]]);
    const stop=new AbortController();
    let read=false;
    const longPath=Array.from({length:100000},(_,i)=>[2+i/50000,2+(i%2)]);
    const row={get geometry(){
      if(!read) setTimeout(()=>stop.abort(),0);
      read=true;
      return {type:'LineString',coordinates:longPath};
    }};
    await assert.rejects(ctx.MapSpatial.queryAsync([row],q,{signal:stop.signal}),{name:'AbortError'});
    assert.equal(read,true);
    if(mode==='csp') assert.equal(terminated,2);
  }
});
