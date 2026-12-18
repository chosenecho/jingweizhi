const assert = require('node:assert/strict');
const { layout } = require('../web/shared/map-labels.js');
const viewport = { width: 240, height: 160 };
const label = (id, x = 120, y = 80, priority = 0) => ({ id, text: id, x, y, width: 40, height: 16, priority });
function check(boxes, v = viewport, gap = 2) {
  for (const b of boxes) {
    assert.ok(b.x >= (v.x || 0) + 2 && b.y >= (v.y || 0) + 2);
    assert.ok(b.x + b.width <= (v.x || 0) + v.width - 2);
    assert.ok(b.y + b.height <= (v.y || 0) + v.height - 2);
    for (const a of boxes) {
      if (a === b) continue;
      assert.ok(a.x + a.width + gap <= b.x || b.x + b.width + gap <= a.x ||
        a.y + a.height + gap <= b.y || b.y + b.height + gap <= a.y);
    }
  }
}
const labels = [label('other'), label('city', 120, 80, 10), label('selected', 120, 80, 20)];
const boxes = layout(labels, viewport);
assert.equal(boxes[0].id, 'selected');
assert.equal(boxes[1].id, 'city');
check(boxes);
assert.deepEqual(layout(labels.slice().reverse(), viewport), boxes);
assert.deepEqual(labels.map(l => l.id), ['other', 'city', 'selected']);
assert.equal(layout([label('z'), label('a')], viewport)[0].id, 'a');
const edges = [[0, 0], [240, 0], [0, 160], [240, 160]].map(([x, y], i) => label(String(i), x, y));
check(layout(edges, viewport));
assert.equal(layout([{ ...label('wide'), width: 300 }], viewport).length, 0);
assert.equal(layout([label('outside', -1)], viewport).length, 0);
assert.deepEqual(layout([], viewport), []);
assert.deepEqual(layout([label('empty')], { width: 0, height: 0 }), []);
assert.equal(layout([label('low', 20, 10), label('selected', 20, 10, 20)], { width: 44, height: 20 })[0].id, 'selected');
assert.throws(() => layout([label('x'), label('x')], viewport));
assert.throws(() => layout([label('nan', NaN)], viewport));
assert.throws(() => layout([], { width: Infinity, height: 100 }));
let seed = 7;
const random = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 4294967296);
const dense = Array.from({ length: 3000 }, (_, i) => ({
  ...label(String(i), random() * 1000 + 50, random() * 600 + 30, i % 3),
  width: 10 + random() * 90, height: 12 + random() * 12,
}));
const bigViewport = { x: 50, y: 30, width: 1000, height: 600 };
const denseBoxes = layout(dense, bigViewport);
check(denseBoxes, bigViewport);
assert.ok(denseBoxes.length > 100);
assert.deepEqual(layout(dense.slice().reverse(), bigViewport), denseBoxes);
const marker = {x:105,y:65,width:30,height:30};
const controls = {x:138,y:45,width:102,height:70};
const around = layout([label('Tokyo')],viewport,{offset:8,obstacles:[marker,controls]});
assert.equal(around.length,1);
assert.ok(around[0].x+around[0].width<=marker.x-2);
assert.deepEqual(layout(labels,viewport,{obstacles:[{x:-10,y:-10,width:400,height:200}]}),[]);
assert.throws(()=>layout(labels,viewport,{obstacles:[{x:NaN,y:0,width:1,height:1}]}),TypeError);
console.log('map label tests passed');
