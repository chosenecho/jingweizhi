/* Comparisons describe the records actually selected in each snapshot. */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MapAnalysis = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  function byId(objects) {
    const unique = new Map();
    // Retain non-overlapping observations from duplicate source rows. If
    // two sources disagree on the same key/unit/date, neither value wins.
    for (const object of objects) {
      if(typeof object.id!=='string'||!object.id.trim()) throw new TypeError('stable ID required');
      const previous=unique.get(object.id);
      if(!previous) {unique.set(object.id,object);continue;}
      const merged={...previous,observations:[...(previous.observations||[]),...(object.observations||[])]};
      if(previous.category!==object.category) merged.categoryConflict=true;
      if(!previous.coordinates && object.coordinates) merged.coordinates=object.coordinates;
      if(!previous.geometry && object.geometry) merged.geometry=object.geometry;
      unique.set(object.id,merged);
    }
    return unique;
  }
  function valid(observation, key) {
    return observation && (!key || observation.key === key) && observation.key && observation.unit &&
      Number.isFinite(observation.value) && observation.value >= 0;
  }
  function observations(object,key) {
    if(object.categoryConflict) return [];
    const values=new Map();
    for(const item of object.observations||[]) {
      if(!valid(item,key)) continue;
      const tag=JSON.stringify([item.key,item.unit,item.date||null]);
      if(!values.has(tag)) values.set(tag,item);
      else if(values.get(tag)?.value!==item.value) values.set(tag,null);
    }
    return values.values();
  }
  function collect(unique, key, limit = Infinity) {
    const groups = new Map(),categoryCounts = new Map();
    const omittedKnown = new Set();
    let omitted = 0;
    for (const object of unique.values()) {
      categoryCounts.set(object.category,(categoryCounts.get(object.category)||0)+1);
      const seen = new Set();
      for (const observation of observations(object,key)) {
        if (!valid(observation, key)) continue;
        const date = observation.date || null;
        // Unknown dates cannot establish comparability between distinct records.
        const identity = JSON.stringify([object.category,observation.key,observation.unit,date,date===null?object.id:null]);
        if (seen.has(identity)) continue;
        seen.add(identity);
        // Keep accumulating displayed groups. Undated groups are unique to this
        // object, so skipped ones need no storage beyond its local seen set.
        if (groups.size >= limit && !groups.has(identity)) {
          if (date === null) omitted++;
          else omittedKnown.add(identity);
          continue;
        }
        if (!groups.has(identity)) groups.set(identity,{category:object.category,key:observation.key,
          unit:observation.unit,date,source_date:observation.source_date??null,
          notes:observation.notes||'',sum:0,withValue:0,missing:0,recordCount:0,ids:[]});
        const group = groups.get(identity);
        group.sum += observation.value;group.withValue++;group.ids.push(object.id);
      }
    }
    for (const group of groups.values()) {
      group.recordCount = categoryCounts.get(group.category);
      group.missing = group.recordCount - group.withValue;
    }
    const sorted = Array.from(groups.values(), group => ({group,
      order: JSON.stringify([group.category,group.key,group.unit,group.date,group.ids])}));
    sorted.sort((a,b) => a.order.localeCompare(b.order));
    return {observationGroups: sorted.map(entry => entry.group), omittedObservationGroups: omitted + omittedKnown.size};
  }
  function observationGroups(objects, key) {
    return collect(byId(objects), key).observationGroups;
  }
  function isComparable(objects, key) {
    const unique = byId(objects);
    if (unique.size < 2) return false;
    let first, category;
    for (const object of unique.values()) {
      let found = false;
      for (const observation of observations(object,key)) {
        if (!valid(observation, key)) continue;
        if (!observation.date) return false;
        if (!first) {
          first = observation;
          category = object.category;
        }
        if (object.category !== category || observation.key !== first.key ||
            observation.unit !== first.unit || observation.date !== first.date) return false;
        found = true;
      }
      if (!found) return false;
    }
    return true;
  }
  function comparable(objects, key) {
    const groups=observationGroups(objects,key);
    const count=new Set(objects.map(o=>o.id)).size;
    return {comparable:groups.length===1 && groups[0].date!==null && groups[0].withValue>=2 && groups[0].withValue===count,groups};
  }
  function distribution(unique,read) {
    const counts=new Map();
    for(const object of unique.values()) {
      const label=read(object)||'未注明';
      counts.set(label,(counts.get(label)||0)+1);
    }
    return Object.fromEntries(counts);
  }
  function snapshot(objects, label, condition, spatial) {
    const stats = spatial.summarize(objects);
    const unique = byId(objects);
    const ids = [...unique.keys()].sort();
    return {label, condition, ids, count: stats.count, located: stats.locatedCount,
      missing: stats.missingCoordinatesCount, categories: stats.categories,
      precisions:distribution(unique,o=>o.precision), dates:distribution(unique,o=>o.date),
      geometryTypes:distribution(unique,o=>o.geometry?.type||(o.coordinates?'Point':'无几何')),
      ...collect(unique, undefined, 20)};
  }
  function compare(a, b) {
    if (!a || !b || !Array.isArray(a.ids) || !Array.isArray(b.ids)) throw new TypeError('two snapshots are required');
    const left = new Set(a.ids), right = new Set(b.ids);
    let both = 0;
    for (const id of left) if (right.has(id)) both++;
    return {both, onlyA: left.size - both, onlyB: right.size - both};
  }
  return Object.freeze({snapshot, compare, observationGroups, comparable, isComparable});
});
