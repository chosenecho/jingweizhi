const test = require('node:test');
const assert = require('node:assert/strict');
require('../web/shared/map-filters.js');

const filter = query => globalThis.MapFilters.compile(new URLSearchParams(query));
const capacity = value => ({key: 'power_capacity', unit: 'MW', value});

test('empty filters keep incomplete records and ignore unrelated URL parameters', () => {
  assert.equal(filter('')({}), true);
  assert.equal(filter('position=&recordYear=&recordStatus=&capacityMin=&capacityMax=&q=test')({}), true);
});

test('position accepts valid longitude and latitude including zero', () => {
  for (const coordinates of [[0, 0], [-180, 90], [180, -90]]) {
    assert.equal(filter('position=located')({coordinates}), true);
  }
  for (const coordinates of [null, undefined, [], ['0', 1], [0, NaN], [181, 0], [1, -91]]) {
    assert.equal(filter('position=unlocated')({coordinates}), true);
    assert.equal(filter('position=located')({coordinates}), false);
  }
});

test('record year requires an unambiguous calendar date or year', () => {
  const matches = filter('recordYear=2024');
  assert.equal(matches({date: '2024'}), true);
  assert.equal(matches({date: '2024-02-29'}), true);
  for (const date of [null, undefined, '2023', '2024-02-30', '2024-01', '2024-01-02 获取', '来源获取日期 2024', '2024/2025']) {
    assert.equal(matches({date, source_date: '2024', observations: [{date: '2024'}]}), false);
  }
});

test('status must be explicit and exact', () => {
  const matches = filter('recordStatus=历史');
  assert.equal(matches({historical: true, source: {status: '历史'}}), false);
  assert.equal(matches({status: '历史记录'}), false);
  assert.equal(matches({status: '历史'}), true);
});

test('zero MW is distinct from missing, malformed and unrelated measurements', () => {
  const matches = filter('capacityMax=0');
  assert.equal(matches({observations: [capacity(0)]}), true);
  for (const observations of [undefined, null, [], [null], [capacity(null)], [capacity('0')],
    [capacity(-1)], [{...capacity(0), unit: 'GW'}], [{...capacity(0), key: 'other'}]]) {
    assert.equal(matches({observations, power_capacity: 0}), false);
  }
  assert.equal(filter('capacityMin=0')({observations: [capacity(Infinity)]}), false);
});

test('both bounds apply to one measurement and record year does not date it', () => {
  const matches = filter('capacityMin=1.5&capacityMax=2&recordYear=2024');
  const obs = {...capacity(1.5), date: null, source_date: '2024'};
  assert.equal(matches({observations: [obs]}), false);
  assert.equal(matches({date: '2024', observations: [obs]}), true);
  assert.equal(obs.date, null);
  assert.equal(matches({date: '2024', observations: [capacity(2)]}), true);
  assert.equal(matches({date: '2024', observations: [capacity(1), capacity(3)]}), false);
});

test('malformed criteria fail at compilation', () => {
  for (const query of ['position=any', 'recordYear=123', 'recordYear=2024x', 'recordStatus=+',
    'capacityMin=-1', 'capacityMax=Infinity', 'capacityMin=NaN', 'capacityMin=0xA',
    'capacityMax=+', 'capacityMin=1&capacityMax=0']) assert.throws(() => filter(query), RangeError);
});
