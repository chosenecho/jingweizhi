/* Offline vector queries. WGS84 [longitude, latitude], distances in kilometres.
 * Polygon edges are straight in unwrapped longitude/latitude space, with the
 * shorter longitudinal arc selected for each edge. A winding ring requires an
 * explicit north/south pole to disambiguate its interior. Rings may be open or closed. All boundaries,
 * including hole boundaries, belong to the polygon.
 */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MapSpatial = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function createSpatial() {
  'use strict';
  const EARTH_RADIUS_KM = 6371.0088;
  const RAD = Math.PI / 180;

  function coordinate(value, label = 'coordinates') {
    if (!Array.isArray(value) || value.length !== 2 ||
        !Number.isFinite(value[0]) || !Number.isFinite(value[1]) || Math.abs(value[0]) > 180 || Math.abs(value[1]) > 90) {
      throw new TypeError(label + ' must be finite [longitude, latitude] within [-180,180] × [-90,90]');
    }
    return value;
  }

  function boundsValue(bounds) {
    if (!Array.isArray(bounds) || bounds.length !== 4 || !bounds.every(Number.isFinite)) {
      throw new TypeError('bounds must be finite [west,south,east,north]');
    }
    coordinate(bounds.slice(0, 2), 'bounds west/south');
    coordinate(bounds.slice(2), 'bounds east/north');
    if (bounds[1] > bounds[3]) throw new RangeError('bounds south must not exceed north');
    return bounds;
  }

  function longitudeDelta(value) {
    return ((value + 180) % 360 + 360) % 360 - 180;
  }

  function distanceKm(a, b) {
    coordinate(a); coordinate(b);
    const dlat = (b[1] - a[1]) * RAD;
    const dlon = longitudeDelta(b[0] - a[0]) * RAD;
    const h = Math.sin(dlat / 2) ** 2 +
      Math.cos(a[1] * RAD) * Math.cos(b[1] * RAD) * Math.sin(dlon / 2) ** 2;
    return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(Math.max(0, Math.min(1, h))));
  }

  function containsBounds(point, bounds) {
    const [west, south, east, north] = bounds;
    if (point[1] < south || point[1] > north) return false;
    if (Math.abs(point[1]) === 90) return true;
    const includes = lon => west <= east ? lon >= west && lon <= east : lon >= west || lon <= east;
    return includes(point[0]) || (Math.abs(point[0]) === 180 && includes(-point[0]));
  }

  function inBounds(point, bounds) {
    return containsBounds(coordinate(point), boundsValue(bounds));
  }

  function objectList(objects) {
    if (!Array.isArray(objects)) throw new TypeError('objects must be an array');
    for (const object of objects) {
      if (!object || typeof object !== 'object' || Array.isArray(object)) {
        throw new TypeError('each object must be a record');
      }
      if (object.coordinates != null) coordinate(object.coordinates);
    }
    return objects;
  }

  function queryBounds(objects, bounds) {
    boundsValue(bounds);
    return objectList(objects).filter(compileQuery({type:'bounds',bounds}));
  }

  // Missing extents on older snapshots require a full scan. Explicit null
  // means that the current generator found no located objects in this shard.
  function intersectsChunk(extent, bounds) {
    if (extent === undefined) return true;
    if (extent === null) return false;
    const [w,s,e,n] = boundsValue(extent);
    const [west,south,east,north] = boundsValue(bounds);
    if (s > north || n < south) return false;
    if (s === -90 && south === -90 || n === 90 && north === 90) return true;
    if (w > e) return true;
    if (west > east) return e >= west || w <= east;
    return (e >= west && w <= east) || (w === -180 && east === 180) ||
      (e === 180 && west === -180);
  }

  const EPS = 1e-10;
  const same = (a,b) => a[0] === b[0] && a[1] === b[1];
  const shifted = (a,n) => [a[0]+360*n,a[1]];

  function unwrap(line) {
    if (!Array.isArray(line) || line.length < 2) throw new TypeError('line requires two vertices');
    let offset = 0;
    return line.map((p,i) => {
      coordinate(p,'vertex');
      if (i) {
        const dx = p[0]-line[i-1][0];
        if (dx > 180) offset -= 360;
        if (dx < -180) offset += 360;
      }
      return [p[0]+offset,p[1]];
    });
  }
  function segments(points) {
    return points.slice(1).map((p,i) => [points[i],p]);
  }
  function polygonValue(polygon,pole) {
    if (!Array.isArray(polygon) || !polygon.length) throw new TypeError('polygon requires an outer ring');
    if (pole != null && !['north','south'].includes(pole)) throw new RangeError('unknown pole');
    return polygon.map(ring => {
      if (!Array.isArray(ring) || ring.length < 3) throw new TypeError('ring requires three vertices');
      const points = unwrap(same(ring[0],ring.at(-1)) ? ring : [...ring,ring[0]]);
      const turns = Math.round((points.at(-1)[0]-points[0][0])/360);
      if (Math.abs(turns)>1 || turns && !pole) throw new RangeError('specify the enclosed pole for winding rings');
      let lo=Infinity, hi=-Infinity, area=0;
      const edges=segments(points);
      for (const [a,b] of edges) {
        lo=Math.min(lo,a[0]); hi=Math.max(hi,a[0]);
        area+=orientation(points[0],a,b);
      }
      if (!turns && Math.abs(area)<1e-12) throw new RangeError('polygon ring must enclose nonzero area');
      // Longitude buckets accelerate repeated point and raster predicates.
      const columns=edges.length>48?Array.from({length:360},()=>[]):null;
      if(columns) for(const edge of edges) {
        const u=edge[0][0],v=edge[1][0];
        for(let i=Math.floor(Math.min(u,v)-EPS);i<=Math.floor(Math.max(u,v)+EPS);i++)
          columns[(i%360+360)%360].push(edge);
      }
      return {points,edges,columns,turns,pole:turns ? pole : null,width:hi-lo};
    });
  }

  // Vertical ray on the cylinder. A south cap starts inside. No artificial
  // seam to the pole participates in boundary tests, including inside holes.
  function ringLocation(point,ring) {
    const y=point[1];
    let inside=ring.pole==='south';
    const candidates=ring.columns?ring.columns[(Math.floor(point[0])%360+360)%360]:ring.edges;
    for (const [a,b] of candidates) {
      const dx=b[0]-a[0],dy=b[1]-a[1];
      const x=point[0]+360*Math.round(((a[0]+b[0])/2-point[0])/360);
      if (x<Math.min(a[0],b[0])-EPS || x>Math.max(a[0],b[0])+EPS) continue;
      if (Math.abs((x-a[0])*dy-(y-a[1])*dx)<=EPS*Math.hypot(dx,dy) &&
          y>=Math.min(a[1],b[1])-EPS && y<=Math.max(a[1],b[1])+EPS) return 2;
      if ((a[0]>x)!==(b[0]>x) && y>a[1]+(x-a[0])*dy/dx) inside=!inside;
    }
    return inside?1:0;
  }

  function containsPolygon(point, rings) {
    const outer = ringLocation(point, rings[0]);
    if (!outer) return false;
    if (outer === 2) return true;
    for (const hole of rings.slice(1)) {
      const location = ringLocation(point, hole);
      if (location === 2) return true;
      if (location === 1) return false;
    }
    return true;
  }

  function pointInPolygon(point, polygon,pole) {
    coordinate(point);
    return containsPolygon(point, polygonValue(polygon,pole));
  }

  function compilePolygon(polygon,pole) {
    const rings = polygonValue(polygon,pole);
    return point => containsPolygon(coordinate(point), rings);
  }

  function queryPolygon(objects, polygon) {
    return objectList(objects).filter(compileQuery({type:'polygon',rings:polygon}));
  }

  function withinRadius(objects, center, radiusKm) {
    coordinate(center);
    if (!Number.isFinite(radiusKm) || radiusKm < 0) throw new RangeError('radiusKm must be finite and nonnegative');
    return objectList(objects).filter(compileQuery({type:'radius',center,radiusKm}));
  }

  function orientation(a, b, c) {
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
  }

  function intersects(a, b, c, d) {
    for (let k = 0; k < 2; k++) {
      if (Math.max(a[k], b[k]) < Math.min(c[k], d[k]) ||
          Math.max(c[k], d[k]) < Math.min(a[k], b[k])) return false;
    }
    return orientation(a, b, c) * orientation(a, b, d) <= 0 &&
      orientation(c, d, a) * orientation(c, d, b) <= 0;
  }

  // Check every periodic copy whose longitude interval can overlap.
  function eachCopy(a,b,c,d,visit) {
    if (Math.max(a[1],b[1]) < Math.min(c[1],d[1]) || Math.min(a[1],b[1]) > Math.max(c[1],d[1])) return false;
    const first=Math.ceil((Math.min(a[0],b[0])-Math.max(c[0],d[0])-EPS)/360);
    const last=Math.floor((Math.max(a[0],b[0])-Math.min(c[0],d[0])+EPS)/360);
    for(let n=first;n<=last;n++) if(visit(n?shifted(c,n):c,n?shifted(d,n):d)) return true;
    return false;
  }

  function ringsIntersect(a,b) {
    return a.edges.some(([p,q])=>b.edges.some(([c,d])=>eachCopy(p,q,c,d,(u,v)=>intersects(p,q,u,v))));
  }

  function validateSimpleRing(ring) {
    const {edges,turns}=ring;
    if (!turns && ring.width>=360 || ring.points.some(v=>Math.abs(v[1])===90)) {
      throw new RangeError('invalid globe span or ring touching a pole');
    }
    for (let i=0;i<edges.length;i++) {
      const [a,b]=edges[i], c=i+1<edges.length?edges[i+1][1]:shifted(edges[0][1],turns);
      if (Math.abs(a[0]-b[0])===180) throw new RangeError('ambiguous 180 degree edge');
      if (!orientation(a,b,c) && (a[0]-b[0])*(c[0]-b[0])+(a[1]-b[1])*(c[1]-b[1])>=0) {
        throw new RangeError('duplicate vertex or backtracking edge');
      }
      for(let j=i+2;j<edges.length;j++) {
        if (i===0 && j===edges.length-1) continue;
        const [u,v]=edges[j];
        if (turns ? eachCopy(a,b,u,v,(p,q)=>intersects(a,b,p,q)) : intersects(a,b,u,v)) {
          throw new RangeError('self-intersecting ring');
        }
      }
    }
  }

  // Bound quadratic topology checks across all parts, counting supplied closing vertices.
  function multiPolygonValue(polygons,pole) {
    if (!Array.isArray(polygons) || !polygons.length) throw new TypeError('multipolygon requires polygons');
    let count = 0;
    for (const polygon of polygons) {
      if (!Array.isArray(polygon) || !polygon.length) throw new TypeError('polygon requires rings');
      for (const ring of polygon) {
        if (!Array.isArray(ring) || ring.length < 3) throw new TypeError('ring requires at least three vertices');
        count += ring.length;
        if (count > 2000) throw new RangeError('maximum of 2000 vertices per query');
      }
    }
    return polygons.map(polygon => {
      const rings = polygonValue(polygon,pole);
      rings.forEach(validateSimpleRing);
      for (let i = 1; i < rings.length; i++) {
        const hole = rings[i];
        if ((hole.turns && !rings[0].turns) || ringLocation(hole.points[0], rings[0]) !== 1 || ringsIntersect(hole, rings[0])) {
          throw new RangeError('hole must lie strictly inside outer ring');
        }
        for (let j = 1; j < i; j++) {
          const other = rings[j];
          if (ringsIntersect(hole, other) || ringLocation(hole.points[0], other) || ringLocation(other.points[0], hole)) {
            throw new RangeError('holes must be disjoint');
          }
        }
      }
      return rings;
    });
  }

  function compileMultiPolygon(polygons,pole) {
    const parts = multiPolygonValue(polygons,pole);
    return point => {
      coordinate(point);
      return parts.some(rings => containsPolygon(point, rings));
    };
  }

  function queryMultiPolygon(objects, polygons) {
    return objectList(objects).filter(compileQuery({type:'multipolygon',polygons}));
  }

  // Green's theorem on the equal-area cylinder (λ, sin φ). Integrate sin φ dλ
  // exactly along each linear lon/lat edge using mean sin φ = sin(mid) sinc(Δφ/2).
  // Subtract a constant reference to avoid cancellation for small high-latitude rings.
  function ringSteradians({points,turns,pole}) {
    const ref = points[0][1] * RAD;
    const sign=pole==='north'?1:-1;
    // Close the unwrapped path via two meridians and the selected pole.
    let sum = -turns*2*Math.PI*sign*2*Math.sin((Math.PI/2-sign*ref)/2)**2;
    for (let i = 1, j = 0; i < points.length; j = i++) {
      const [x,y] = points[j], [u,v] = points[i];
      const half = (v-y) * RAD / 2, mid = (y+v) * RAD / 2;
      const correction = Math.abs(half) < 1e-4 ? -half * half / 6 : Math.sin(half)/half - 1;
      const difference = 2 * Math.cos((mid+ref)/2) * Math.sin((mid-ref)/2);
      sum += (u-x) * RAD * (difference + Math.sin(mid) * correction);
    }
    return Math.abs(sum);
  }

  // Mean-radius sphere, same model as distanceKm. For fixed lon/lat footprints
  // local area scale differs from WGS84 ellipsoid by about +0.45% at equator
  // to -0.89% near poles. Radius queries also use spherical distances.
  function queryAreaKm2(query) {
    const r = EARTH_RADIUS_KM;
    if(query?.relation!=null && !['intersects','within'].includes(query.relation)) throw new RangeError('unknown spatial relation');
    if (query?.type === 'bounds') {
      const [w,s,e,n] = boundsValue(query.bounds);
      const width = (e-w + (e < w ? 360 : 0)) * RAD;
      return r*r * width * 2 * Math.cos((n+s)*RAD/2) * Math.sin((n-s)*RAD/2);
    }
    if (query?.type === 'radius') {
      withinRadius([], query.center, query.radiusKm);
      return 4 * Math.PI * r*r * Math.sin(Math.min(Math.PI, query.radiusKm/r)/2)**2;
    }
    if (query?.type !== 'polygon' && query?.type !== 'multipolygon') throw new TypeError('unsupported query type');
    const parts = multiPolygonValue(query.type === 'polygon' ? [query.rings] : query.polygons, query.pole);
    let area = 0;
    for (let i = 0; i < parts.length; i++) {
      const part = parts[i];
      // OR point queries tolerate overlap. Summation requires disjoint parts.
      for (let j = 0; j < i; j++) {
        const other = parts[j];
        if (containsPolygon(part[0].points[0], other) || containsPolygon(other[0].points[0], part) ||
            part.some(a => other.some(b => ringsIntersect(a,b)))) {
          throw new RangeError('area requires disjoint, non-touching polygons');
        }
      }
      area += part.reduce((total, ring, index) => total + (index ? -1 : 1) * ringSteradians(ring), 0);
    }
    return area * r*r;
  }

  // Split a segment on the real boundary crossings, including both ends
  // of collinear overlaps. Membership is constant between consecutive cuts.
  function cutParameters(a,b,edges) {
    const cuts=[0,1],dx=b[0]-a[0],dy=b[1]-a[1];
    for(const [c,d] of edges) eachCopy(a,b,c,d,(u,v)=>{
      if(!intersects(a,b,u,v)) return false;
      const den=dx*(v[1]-u[1])-dy*(v[0]-u[0]);
      if(den) cuts.push(Math.max(0,Math.min(1,orientation(u,v,a)/den)));
      else {
        const dim=Math.abs(dx)>Math.abs(dy)?0:1;
        for(const p of [u,v]) {
          const t=(p[dim]-a[dim])/(b[dim]-a[dim]);
          if(t>0 && t<1) cuts.push(t);
        }
      }
      return false;
    });
    return cuts.sort((x,y)=>x-y);
  }
  const normalize=x=>x>=-180&&x<=180?x:longitudeDelta(x);
  function interpolate(a,b,t) {
    return [normalize(a[0]+t*(b[0]-a[0])),a[1]+t*(b[1]-a[1])];
  }
  function intervalMatches(a,b,edges,test) {
    const cuts=cutParameters(a,b,edges);
    for(let i=1;i<cuts.length;i++) {
      if(cuts[i]>cuts[i-1] && test(interpolate(a,b,(cuts[i]+cuts[i-1])/2))) return true;
    }
    return false;
  }
  function planarSelection(contains,edges) {
    function segment([a,b],within) {
      if(!within) return contains(interpolate(a,b,0)) || contains(interpolate(a,b,1)) ||
        edges.some(([c,d])=>eachCopy(a,b,c,d,(p,q)=>intersects(a,b,p,q)));
      return contains(interpolate(a,b,0)) && contains(interpolate(a,b,1)) &&
        !intervalMatches(a,b,edges,p=>!contains(p));
    }
    function* polygon(rings,within) {
      const boundary=rings.flatMap(r=>r.edges);
      for(const edge of boundary) {
        if(segment(edge,within)!==within) return !within;
        yield;
      }
      if(!within) {
        for(const [p] of edges) {
          if(containsPolygon(p,rings)) return true;
          yield;
        }
        return false;
      }
      // Enclosing a query hole (or its complement around a pole) violates
      // coverage even when every subject boundary lies in the selection.
      for (const pole of [[0,-90],[0,90]]) if(containsPolygon(pole,rings)&&!contains(pole)) return false;
      const interior=p=>ringLocation(p,rings[0])===1 && !rings.slice(1).some(r=>ringLocation(p,r));
      for(const [a,b] of edges) {
        if(intervalMatches(a,b,boundary,interior)) return false;
        yield;
      }
      // A face identical to a query hole shares every boundary point but
      // none of the interior. Probe an interior interval of the subject.
      const xs=[...new Set(rings[0].points.map(p=>p[0]))].sort((a,b)=>a-b);
      for(let i=1;i<xs.length;i++) {
        yield;
        const x=(xs[i-1]+xs[i])/2, start=[x,-90],end=[x,90];
        const cuts=cutParameters(start,end,boundary);
        for(let j=1;j<cuts.length;j++) {
          const p=interpolate(start,end,(cuts[j-1]+cuts[j])/2);
          if(interior(p)) return contains(p);
        }
      }
      return false;
    }
    return {contains,segment,polygon};
  }

  // Test whether some point along a linear lon/lat edge is closer than
  // a threshold. Linear interpolation error of haversine is <= max|h''|/8
  // on [0,1]. Prune entire intervals using that bound, refining tangencies.
  function edgeNear([a,b],center,km,inclusive,far=false) {
    if(km<0) return false;
    const limit=Math.sin(Math.min(Math.PI,km/EARTH_RADIUS_KM)/2)**2;
    const lambda=(a[0]-center[0])*RAD, phi=a[1]*RAD, target=center[1]*RAD;
    const dx=(b[0]-a[0])*RAD, dy=(b[1]-a[1])*RAD;
    const cos=Math.abs(center[1])===90?0:Math.cos(target);
    const curvature=(Math.abs(Math.sin(target))*dy*dy+cos*(dx*dx+dy*dy))/2;
    const h=t=>Math.sin((phi+t*dy-target)/2)**2+
      cos*Math.cos(phi+t*dy)*Math.sin((lambda+t*dx)/2)**2;
    const hit=v=>far ? (inclusive?v>=limit:v>limit) : (inclusive?v<=limit:v<limit);
    // Exact extrema on a meridian or parallel; also handles constant
    // distance edges without exponential subdivision at a tangent.
    if(dx===0 || dy===0) {
      if(hit(h(0)) || hit(h(1))) return true;
      if(dx===0 && dy===0) return false;
      const phase=dy===0 ? -lambda : Math.atan2(Math.sin(target),cos*Math.cos(lambda))-phi;
      for(let k=-4;k<=4;k++) {
        const t=(phase+k*Math.PI)/(dy===0?dx:dy);
        if(t>0 && t<1 && hit(h(t))) return true;
      }
      return false;
    }
    function visit(l,r,hl,hr,depth) {
      if(hit(hl)||hit(hr)) return true;
      const error=curvature*(r-l)**2/8;
      if(!depth || !error || (far ? Math.max(hl,hr)+error<limit : Math.min(hl,hr)-error>limit)) return false;
      const mid=(l+r)/2,hm=h(mid);
      if(hit(hm)) return true;
      if(hl===hm && hr===hm && error<1e-15) return false;
      return visit(l,mid,hl,hm,depth-1)||visit(mid,r,hm,hr,depth-1);
    }
    return visit(0,1,h(0),h(1),48);
  }
  function circleSelection(center,radiusKm) {
    coordinate(center);
    if(!Number.isFinite(radiusKm)||radiusKm<0) throw new RangeError('radiusKm must be finite and nonnegative');
    const r=radiusKm+1e-9, half=Math.PI*EARTH_RADIUS_KM;
    const opposite=[longitudeDelta(center[0]+180),-center[1]];
    const contains=p=>r<=half/2?distanceKm(center,p)<=r:distanceKm(opposite,p)>=half-r;
    function segment(edge,within) {
      if(r>=half) return true;
      if(r<=half/2) return within ? !edgeNear(edge,center,r,false,true) : edgeNear(edge,center,r,true);
      return within ? !edgeNear(edge,opposite,half-r,false) : edgeNear(edge,opposite,half-r,true,true);
    }
    function* polygon(rings,within) {
      if(r>=half) return true;
      // The only interior extrema of distance on a sphere are the center
      // and its antipode. All other candidates occur on the boundary.
      if(containsPolygon(within?opposite:center,rings)) return !within;
      for(const ring of rings) for(const edge of ring.edges) {
        if(segment(edge,within)!==within) return !within;
        yield;
      }
      return within;
    }
    return {contains,segment,polygon};
  }

  function selection(query) {
    if(query?.type==='radius') return circleSelection(query.center,query.radiusKm);
    if(query?.type==='bounds') {
      const [w,s,e,n]=boundsValue(query.bounds),u=e<w?e+360:e;
      const edges=segments([[w,s],[u,s],[u,n],[w,n],[w,s]]);
      // For a 360° band, the meridians are not real selection boundaries.
      if(u-w===360) {edges.pop();edges.splice(1,1);}
      return planarSelection(p=>containsBounds(p,query.bounds),edges);
    }
    if(!['polygon','multipolygon'].includes(query?.type)) throw new TypeError('unsupported query type');
    const parts=multiPolygonValue(query.type==='polygon'?[query.rings]:query.polygons,query.pole);
    return planarSelection(p=>parts.some(rings=>containsPolygon(p,rings)),parts.flat(1).flatMap(r=>r.edges));
  }

  function compileQuery(query) {
    const mode=query?.relation??'intersects';
    if(!['within','intersects'].includes(mode)) throw new RangeError('unknown spatial relation');
    const within=mode==='within',area=selection(query);
    const point=p=>area.contains(coordinate(p));
    function* steps(object) {
      const geometry=object.geometry;
      if(!geometry) return object.coordinates!=null && point(object.coordinates);
      const multi=geometry.type.startsWith('Multi');
      const kind=multi?geometry.type.slice(5):geometry.type;
      const parts=multi?geometry.coordinates:[geometry.coordinates];
      if(!Array.isArray(parts)||!parts.length) throw new TypeError('empty geometry');
      for(const part of parts) {
        if(kind==='Point') {
          if(point(part)!==within) return !within;
        } else if(kind==='LineString') {
          for(const edge of segments(unwrap(part))) {
            if(area.segment(edge,within)!==within) return !within;
            yield;
          }
        } else if(kind==='Polygon') {
          const result=yield* area.polygon(polygonValue(part,geometry.pole),within);
          if(result!==within) return !within;
        } else throw new TypeError('unsupported geometry type');
        yield;
      }
      return within;
    }
    function match(object) {
      if(!object.geometry) return object.coordinates!=null && point(object.coordinates);
      const iterator=steps(object);
      let result;
      do {result=iterator.next();} while(!result.done);
      return result.value;
    }
    // The synchronous API and the CSP fallback use identical predicates.
    match.steps=steps;
    return match;
  }

  function checkSignal(signal) {
    if(signal?.aborted) {
      const error=new Error('已取消');
      error.name='AbortError';
      throw error;
    }
  }

  // A blob worker works on file:// without fetching another script. Reuse
  // exactly this implementation and send only geometry in bounded batches.
  function workerMain(createSpatial) {
    let match;
    self.onmessage=({data})=>{
      try {
        if(data.query) match=createSpatial().compileQuery(data.query);
        const indices=[];
        data.rows.forEach((row,i)=>{if(match(row)) indices.push(i);});
        self.postMessage({indices});
      } catch(e) { self.postMessage({error:e.message}); }
    };
  }
  async function queryAsync(objects,query,{signal,onProgress,batchSize=1024}={}) {
    if(!Array.isArray(objects)) throw new TypeError('objects must be an array');
    if(!Number.isInteger(batchSize)||batchSize<1) throw new RangeError('invalid batch size');
    checkSignal(signal);
    const output=[];
    if(typeof Worker==='function' && typeof URL.createObjectURL==='function') {
      const source='('+workerMain.toString()+')('+createSpatial.toString()+')';
      let worker,abort,url,started=false;
      try {
        url=URL.createObjectURL(new Blob([source],{type:'text/javascript'}));
        worker=new Worker(url);
        return await new Promise((resolve,reject)=>{
          let pos=0;
          abort=()=>{try{checkSignal(signal);}catch(e){reject(e);}};
          signal?.addEventListener('abort',abort,{once:true});
          worker.onerror=e=>{e.preventDefault?.();reject(new Error(e.message||'空间计算线程失败'));};
          function send() {
            const rows=objects.slice(pos,pos+batchSize).map(({coordinates,geometry})=>({coordinates,geometry}));
            worker.postMessage({query:pos?null:query,rows});
          }
          worker.onmessage=({data})=>{
            started=true;
            try {
              checkSignal(signal);
              if(data.error) throw new Error(data.error);
              for(const i of data.indices) output.push(objects[pos+i]);
              pos=Math.min(pos+batchSize,objects.length);
              onProgress?.(pos,objects.length);
              checkSignal(signal);
              if(pos===objects.length) resolve(output);
              else send();
            } catch(e){reject(e);}
          };
          send();
        });
      } catch(error) {
        // Startup can fail synchronously or via an asynchronous CSP error.
        // Never retry a failed geometry, cancellation or callback exception.
        checkSignal(signal);
        if(started || error.name==='AbortError') throw error;
      } finally {
        if(abort) signal?.removeEventListener('abort',abort);
        worker?.terminate();
        if(url) URL.revokeObjectURL(url);
      }
    }
    await new Promise(resolve=>setTimeout(resolve,0));
    checkSignal(signal);
    const match=compileQuery(query);
    let last=Date.now();
    for(let i=0;i<objects.length;i++) {
      if(objects[i].geometry) {
        const iterator=match.steps(objects[i]);
        let result=iterator.next();
        while(!result.done) {
          if(Date.now()-last>=12) {
            await new Promise(resolve=>setTimeout(resolve,0));
            checkSignal(signal);
            last=Date.now();
          }
          result=iterator.next();
        }
        if(result.value) output.push(objects[i]);
      } else if(match(objects[i])) output.push(objects[i]);
      if((i+1)%batchSize===0 || Date.now()-last>=12 || i===objects.length-1) {
        onProgress?.(i+1,objects.length);
        checkSignal(signal);
        if(i<objects.length-1) await new Promise(resolve=>setTimeout(resolve,0));
        checkSignal(signal);
        last=Date.now();
      }
    }
    return output;
  }

  /* Count stable IDs once. Multiple categories/countries on duplicate records
   * count once per ID per label, so group totals can exceed count. Missing IDs
   * are rejected to prevent source records being presented as unique objects.
   * recordCount is input rows, independent of source_record_id availability.
   */
  function summarize(objects) {
    objectList(objects);
    const entities = new Map();
    for (const object of objects) {
      if (typeof object.id !== 'string' || !object.id.trim()) throw new TypeError('summarize requires a nonempty stable string id');
      if (!entities.has(object.id)) entities.set(object.id, { located: false, categories: new Set(), countries: new Set() });
      const entity = entities.get(object.id);
      entity.located ||= object.coordinates != null || object.geometry != null;
      for (const [field, target] of [['category', entity.categories], ['country', entity.countries]]) {
        const value = object[field];
        if (value != null && typeof value !== 'string') throw new TypeError(field + ' must be a string or missing');
        if (value && value.trim()) target.add(value);
      }
    }
    // Object.fromEntries safely retains labels such as "__proto__".
    const categories = new Map(), countries = new Map();
    let locatedCount = 0;
    for (const entity of entities.values()) {
      if (entity.located) locatedCount++;
      for (const value of entity.categories) categories.set(value, (categories.get(value) || 0) + 1);
      for (const value of entity.countries) countries.set(value, (countries.get(value) || 0) + 1);
    }
    return { count: entities.size, recordCount: objects.length, locatedCount,
      missingCoordinatesCount: entities.size - locatedCount,
      categories: Object.fromEntries(categories), countries: Object.fromEntries(countries) };
  }

  return Object.freeze({ EARTH_RADIUS_KM, distanceKm, inBounds, queryBounds, intersectsChunk,
    pointInPolygon, compilePolygon, queryPolygon, compileMultiPolygon, queryMultiPolygon,
    queryAreaKm2, withinRadius, summarize, compileQuery, queryAsync, compilePoint:query=>selection(query).contains });
});
