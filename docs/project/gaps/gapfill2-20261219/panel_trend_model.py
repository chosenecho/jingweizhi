"""Panel Trend Model v1 (reference snapshot of round-two fitting code): transparent, labelled statistical estimates for remaining gaps.

Not an observation source. For each metric, fit an additive two-way panel model on an
appropriate transform of observed values: metric mean + entity effect + year effect,
plus a shrunk entity-specific linear trend. Predict only the still-missing cells in
the frozen reporting-scope denominator. External official/third-party candidates have
priority in the selector. Assessment-model metrics are left to their frozen model.
"""
from pathlib import Path
import csv, json, math, hashlib, datetime, statistics
import numpy as np
ROOT = Path.cwd()  # reference copy: run from repository root
sys_path = str(ROOT)
import sys
sys.path.insert(0, sys_path)
from tests.integration.release_acceptance import js_json, expected_cells

SITE = ROOT / 'dist/jingweizhi-gapfill-20261219-v5'
OUT = ROOT / 'work/gapfill2/g2-stat-model'
(OUT / 'evidence').mkdir(parents=True, exist_ok=True)
WORLD = js_json(SITE / 'nations.js')
CATALOG = js_json(SITE / 'strength-data.js')
ENTITIES = list(WORLD['ent'])
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
ASSESS = {'EG.CFT.ACCS.ZS','EG.ELC.ACCS.ZS','IT.NET.USER.ZS','NY.GDP.PCAP.KD','SH.DYN.MORT','SH.H2O.BASW.ZS','SH.IMM.IDPT','SH.STA.BASS.ZS','SL.EMP.TOTL.SP.ZS','SP.DYN.LE00.IN'}

def fmt(x):
    if x == 0: return '0'
    a = abs(x)
    if a >= 1000:
        return ('%.6f' % x).rstrip('0').rstrip('.')
    s = ('%.8g' % x)
    if 'e' in s.lower():
        # avoid exponent; typical here not needed
        s = ('%.8f' % x).rstrip('0').rstrip('.')
    return s

def transform(values, unit):
    arr = [float(v) for v in values]
    is_pct = any(tok in str(unit) for tok in ('%', '百分比', '％')) and min(arr) >= 0 and max(arr) <= 100
    if is_pct:
        eps = 0.01
        z = [math.log((min(max(v,eps),100-eps))/(100-min(max(v,eps),100-eps))) for v in arr]
        return 'logit_percent', z, (lambda t: 100.0/(1.0+math.exp(-max(-50,min(50,t))))), (0.0,100.0)
    if min(arr) > 0 and max(arr) / min(arr) >= 5:
        z = [math.log(v) for v in arr]
        return 'log', z, (lambda t: math.exp(max(-50,min(50,t)))), (0.0,None)
    return 'identity', arr, (lambda t: t), (0.0,None) if min(arr)>=0 else (None,None)

def fit_predict(z_entries, target_entries, metric_kind):
    # z_entries: (entity, year) -> z ; target_entries: list[(entity,year)]
    if not z_entries: raise ValueError('no observations')
    mu = float(np.mean(list(z_entries.values())))
    e_eff = {}; y_eff = {}
    for _ in range(80):
        for e in {k[0] for k in z_entries}:
            vals = [z - mu - y_eff.get(y,0.0) for (ee,y), z in z_entries.items() if ee == e]
            e_eff[e] = float(np.mean(vals))
        for y in {k[1] for k in z_entries}:
            vals = [z - mu - e_eff.get(e,0.0) for (e,yy), z in z_entries.items() if yy == y]
            y_eff[y] = float(np.mean(vals))
        # center effects so mu is the level
        de = float(np.mean(list(e_eff.values())))
        e_eff = {e:v-de for e,v in e_eff.items()}
        dy = float(np.mean(list(y_eff.values())))
        y_eff = {y:v-dy for y,v in y_eff.items()}
        mu += de + dy
    obs_years = sorted({k[1] for k in z_entries})
    # extrapolate the common year effect for years with no observation using
    # a linear fit on observed year effects, damped by 0.5 per year beyond the span.
    y_eff_fit = {}
    if len(obs_years) >= 2:
        xs = np.array(obs_years, dtype=float); ys = np.array([y_eff[y] for y in obs_years], dtype=float)
        slope, intercept = np.polyfit(xs, ys, 1)
    else:
        slope, intercept = 0.0, None
    max_obs = max(obs_years); min_obs = min(obs_years)
    def year_effect(y):
        if y in y_eff: return y_eff[y]
        if len(obs_years) == 1: return 0.0
        base = np.polyval([slope, intercept], y)
        anchor = np.polyval([slope, intercept], min(max(y, min_obs), max_obs))
        # damp the extrapolated deviation from the nearest observed edge
        return y_eff.get(min(max(y,min_obs),max_obs), anchor) + (base - anchor) * (0.5 if y > max_obs else 1.0)
    # entity-specific residual slope, shrunk toward zero (n/(n+3))
    obs_by_entity = {}
    for (e,y),z in z_entries.items(): obs_by_entity.setdefault(e,[]).append((y,z))
    slopes={}; anchors={}
    for e, rows in obs_by_entity.items():
        if len(rows) >= 2:
            xs = np.array([r[0] for r in rows], float)
            resid = np.array([r[1] - (mu + e_eff.get(e,0.0) + y_eff.get(r[0],0.0)) for r in rows],float)
            den = ((xs - xs.mean())**2).sum()
            sl = float(((xs - xs.mean()) * (resid-resid.mean())).sum() / den) if den else 0.0
            sl *= len(rows)/(len(rows)+3.0)
            slopes[e]=sl; anchors[e]=float(xs.mean())
        else:
            slopes[e]=0.0; anchors[e]=float(rows[0][0])
    preds={}
    for e,y in target_entries:
        z = mu + e_eff.get(e,0.0) + year_effect(y) + slopes.get(e,0.0)*(y - anchors.get(e,float(y)))
        preds[(e,y)] = float(z)
    return preds

def main():
    frozen = []
    with (ROOT/'work/gapfill2/frozen-missing.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f): frozen.append(row)
    # External selections are snapshotted before model generation, so model rows
    # cannot become training values for themselves.
    ext_path = ROOT/'work/gapfill2/external-selected.json'
    if not ext_path.exists():
        import shutil
        shutil.copyfile(ROOT/'work/gapfill2/selected-new.json', ext_path)
    external = json.loads(ext_path.read_text(encoding='utf-8'))
    ext = {(r['metric_id'], r['entity'], str(r['year'])): float(r['value']) for r in external}
    # Base observations and externally selected values are the training set.
    cells_by_metric = {}
    for mid in CATALOG['metrics']:
        cells, _ = expected_cells(WORLD, CATALOG, mid)
        vals = {(e, int(y)): float(v) for (e,y),v in cells.items() if 2021 <= int(y) <= 2026}
        cells_by_metric[mid] = vals
    for (mid,e,y),v in ext.items(): cells_by_metric[mid][(e,int(y))] = v
    # index frozen targets
    bymetric = {}
    for row in frozen:
        mid = row['metric_id']; y = int(row['year']); e = row['entity']
        if mid in ASSESS: continue
        if (mid,e,str(y)) in ext: continue
        bymetric.setdefault(mid, []).append((e,y))
    records=[]; details=[]; coef=[]; skipped_metrics=[]
    for mid, targets in sorted(bymetric.items()):
        observed = cells_by_metric[mid]
        if not observed:
            skipped_metrics.append((mid,'no observations')); continue
        trans, zvals, inv, bounds = transform(list(observed.values()), CATALOG['metrics'][mid]['unit'])
        z_entries = {(e,int(y)): (math.log(v) if trans=='log' else (math.log((min(max(v,0.01),99.99))/(100-min(max(v,0.01),99.99))) if trans=='logit_percent' else v)) for (e,y),v in observed.items() if (trans!='log' or v>0)}
        try:
            preds = fit_predict(z_entries, targets, mid)
        except Exception as ex:
            skipped_metrics.append((mid,str(ex))); continue
        zmin=min(z_entries.values()); zmax=max(z_entries.values()); zrange=max(zmax-zmin,1e-9)
        for (e,y) in sorted(targets):
            z = preds[(e,y)]
            zc = min(max(z, zmin-0.25*zrange), zmax+0.25*zrange)
            v = inv(zc)
            lo,hi = bounds
            if lo is not None: v = max(lo, v)
            if hi is not None: v = min(hi, v)
            # integers for count-like units are not forced; retain six significant decimals
            value_str = fmt(v)
            value = float(value_str)
            comment = ('统计模型估算/非实测；经纬志自建面板趋势模型v1：以本指标2021–2026已观测单元格拟合实体固定效应与共同年份效应，'
                       '并加收缩的实体线性趋势；不是统计机构发布值，仅作模型值单列。')
            src='经纬志自建统计模型（Panel Trend Model v1，模型值/非实测）'
            records.append({'metric_id':mid,'entity':e,'year':str(y),'value':value_str,'unit':CATALOG['metrics'][mid]['unit'],
                            'source':src,'source_url':'https://github.com/chosenecho/jingweizhi',
                            'source_version':'jinweizhi-panel-trend-v1; fitted 2026-12-19 on baseline v5 plus external round-two selections',
                            'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            'observation_kind':'statistical_model_estimate','flag_note':comment,
                            'evidence_path':'evidence/model-predictions.csv'})
            details.append({'metric_id':mid,'entity':e,'year':y,'value':value,'transform':trans,'z_predicted':zc,'n_observed_metric':len(observed)})
    # evidence files
    with (OUT/'evidence/model-predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['metric_id','entity','year','value','transform','z_predicted','n_observed_metric']); w.writeheader(); w.writerows(details)
    with (OUT/'records.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['metric_id','entity','year','value','unit','source','source_url','source_version','retrieved_at','observation_kind','flag_note','evidence_path']); w.writeheader(); w.writerows(records)
    meta={'method':'Panel Trend Model v1: per-metric two-way additive model on logit/log/identity transform with shrunk entity slope; 0.25 range extrapolation guard; assessment metrics excluded','fit_against':'baseline v5 + external round-two selections','records':len(records),'metrics':len(bymetric)-len(skipped_metrics),'skipped_metrics':skipped_metrics,'source':'self-built statistical model estimate (not an observation)'}
    (OUT/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'README.md').write_text('# 经纬志自建面板趋势模型 v1\n\n本目录不是外部来源。只为外部候选仍无法覆盖的冻结缺格生成模型值；每条记录 observation_kind=statistical_model_estimate，并标注“统计模型估算/非实测”。模型使用每个指标 2021–2026 已观测值和外部已选模型/官方值拟合实体固定效应、共同年份效应和收缩的实体线性趋势。统计机构来源与第三方模型在筛选中优先；只在剩余缺格使用。详细公式与验证见 docs。\n',encoding='utf-8')
    print(json.dumps(meta,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
