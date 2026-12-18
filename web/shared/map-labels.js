/* Deterministic screen-space label placement. Dimensions must be measured by
 * the caller using the font used for rendering. Higher numeric priority wins.
 * Use a higher priority for selected objects, then cities, then other objects.
 * Coordinates and dimensions use the same units, normally CSS pixels.
 */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MapLabels = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  function layout(labels, viewport, options = {}) {
    const { x = 0, y = 0, width, height } = viewport || {};
    const { padding = 2, gap = 2, offset = 5 } = options;
    if (![x, y, width, height, padding, gap, offset].every(Number.isFinite) ||
        width < 0 || height < 0 || padding < 0 || gap < 0 || offset < 0) {
      throw new TypeError('viewport and spacing must be finite with nonnegative sizes');
    }
    if (!Array.isArray(labels)) throw new TypeError('labels must be an array');
    const ids = new Set();
    const sorted = labels.map(label => {
      if (!label || typeof label.id !== 'string' || !label.id || ids.has(label.id) ||
          typeof label.text !== 'string' ||
          ![label.x, label.y, label.width, label.height, label.priority ?? 0].every(Number.isFinite) ||
          label.width <= 0 || label.height <= 0) {
        throw new TypeError('labels require unique string IDs, text and finite positive dimensions');
      }
      ids.add(label.id);
      return { ...label, priority: label.priority ?? 0 };
    }).sort((a, b) => b.priority - a.priority || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
    const boxes = [], bins = new Map(), cellSize = 64;
    const left = x + padding, top = y + padding;
    const right = x + width - padding, bottom = y + height - padding;
    function cells(box, margin, callback) {
      for (let r = Math.floor((box.y - margin) / cellSize); r <= Math.floor((box.y + box.height + margin) / cellSize); r++) {
        for (let c = Math.floor((box.x - margin) / cellSize); c <= Math.floor((box.x + box.width + margin) / cellSize); c++) {
          callback(c + ',' + r);
        }
      }
    }
    function collides(box) {
      let collision = false;
      const seen = new Set();
      cells(box, gap, key => {
        if (collision) return;
        for (const other of bins.get(key) || []) {
          if (seen.has(other)) continue;
          seen.add(other);
          if (box.x < other.x + other.width + gap && box.x + box.width + gap > other.x &&
              box.y < other.y + other.height + gap && box.y + box.height + gap > other.y) {
            collision = true;
            break;
          }
        }
      });
      return collision;
    }
    function reserve(box) {
      cells(box, 0, key => {
        if (!bins.has(key)) bins.set(key, []);
        bins.get(key).push(box);
      });
    }
    // Keep labels off the visible symbols and controls, even when their
    // anchors are outside the viewport or multiple layers share one location.
    const obstacles = options.obstacles ?? [];
    if (!Array.isArray(obstacles)) throw new TypeError('obstacles must be an array');
    for (const box of obstacles) {
      if (!box || ![box.x, box.y, box.width, box.height].every(Number.isFinite) ||
          box.width < 0 || box.height < 0) throw new TypeError('invalid obstacle');
      const x0 = Math.max(x, box.x), y0 = Math.max(y, box.y);
      const x1 = Math.min(x + width, box.x + box.width), y1 = Math.min(y + height, box.y + box.height);
      if (x1 > x0 && y1 > y0) reserve({x:x0, y:y0, width:x1-x0, height:y1-y0});
    }
    for (const label of sorted) {
      const { x: ax, y: ay, width: w, height: h } = label;
      if (w > right - left || h > bottom - top || ax < x || ax > x + width || ay < y || ay > y + height) continue;
      const distances = obstacles.length ? [offset, offset + 12] : [offset];
      const candidates = distances.flatMap(offset => [
        [ax + offset, ay - h / 2], [ax - offset - w, ay - h / 2],
        [ax - w / 2, ay - offset - h], [ax - w / 2, ay + offset],
        [ax + offset, ay - offset - h], [ax + offset, ay + offset],
        [ax - offset - w, ay - offset - h], [ax - offset - w, ay + offset],
      ]);
      const attempted = new Set();
      for (const [cx, cy] of candidates) {
        const bx = Math.max(left, Math.min(right - w, cx));
        const by = Math.max(top, Math.min(bottom - h, cy));
        const key = bx + ',' + by;
        if (attempted.has(key)) continue;
        attempted.add(key);
        const box = { id: label.id, text: label.text, x: bx, y: by, width: w, height: h };
        if (collides(box)) continue;
        boxes.push(box);
        reserve(box);
        break;
      }
    }
    return boxes;
  }
  return Object.freeze({ layout });
});
