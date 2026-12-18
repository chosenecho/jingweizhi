(function () {
  'use strict';

  function located(c) {
    return Array.isArray(c) && c.length === 2 && c.every(Number.isFinite) &&
      Math.abs(c[0]) <= 180 && Math.abs(c[1]) <= 90;
  }

  // A record date says nothing about the observation period of its measurements.
  function matchesYear(date, year) {
    if (date === year) return true;
    if (typeof date !== 'string' || !date.startsWith(year) || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return false;
    const time = Date.parse(date);
    return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === date;
  }

  function bound(text) {
    if (!text) return null;
    const value = Number(text);
    if (!/^(?:\d+\.?\d*|\.\d+)$/.test(text) || !Number.isFinite(value)) {
      throw new RangeError('容量须为非负有限数值（MW）');
    }
    return value;
  }

  function compile(params) {
    const position = params.get('position');
    const year = params.get('recordYear');
    const status = params.get('recordStatus');
    const min = bound(params.get('capacityMin'));
    const max = bound(params.get('capacityMax'));
    if (position && !['located', 'unlocated'].includes(position)) throw new RangeError('未知定位条件');
    if (year && !/^\d{4}$/.test(year)) throw new RangeError('记录年份须为四位数字');
    if (status && !status.trim()) throw new RangeError('记录状态不能仅含空白');
    if (min !== null && max !== null && min > max) throw new RangeError('容量下限不能大于上限');

    return object => {
      if (position && located(object.coordinates) !== (position === 'located')) return false;
      if (year && !matchesYear(object.date, year)) return false;
      if (status && object.status !== status) return false;
      if (min === null && max === null) return true;
      return Array.isArray(object.observations) && object.observations.some(obs =>
        obs?.key === 'power_capacity' && obs.unit === 'MW' && Number.isFinite(obs.value) &&
        obs.value >= (min ?? 0) && (max === null || obs.value <= max));
    };
  }

  globalThis.MapFilters = {compile};
  if (typeof module === 'object' && module.exports) module.exports = globalThis.MapFilters;
})();
