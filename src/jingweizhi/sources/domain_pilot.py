"""Inventory the local Grokbot batch and build an isolated research pilot.

Run with the local DuckDB dependency available on PYTHONPATH. Outputs are new
files and never replace the registered raw database or formal project inputs.
"""
import argparse
import json
import sqlite3
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[3]
BATCH = ROOT / 'evidence/sources/grokbot-domain-20261216'
RAW = BATCH / 'data.duckdb'
PILOTS = {
    'population': ('population/WPP2024_CSV_files_update.zip!/WPP2024_TotalPopulationBySex_Medium_Update.csv', 'annual population, medium variant, Togo update only'),
    'trade': ('science/innovation-trade/UNCTAD_US_IctGoods.csv.7z!/US_IctGoods.csv', 'ICT goods trade, China reporter and 2020-2022 sample'),
    'electricity': ('energy/power-emissions/ember/release_generation_monthly_global.csv', 'monthly electricity generation, China 2020-2022 sample'),
}

def build(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    manifest = json.loads((BATCH / 'manifest.json').read_text(encoding='utf-8'))
    raw = duckdb.connect(str(RAW), read_only=True)
    catalog = sqlite3.connect(output / 'catalog.sqlite')
    catalog.executescript('''
    CREATE TABLE asset(id TEXT PRIMARY KEY,path TEXT,domain TEXT,size INTEGER,sha256 TEXT,source_claims TEXT,license_status TEXT);
    CREATE TABLE item(id TEXT PRIMARY KEY,asset_id TEXT,member TEXT,kind TEXT,table_name TEXT,row_count INTEGER,status TEXT,detail TEXT,columns_json TEXT);
    CREATE INDEX item_asset ON item(asset_id);
    CREATE INDEX item_member ON item(member);
    CREATE TABLE field_profile(item_id TEXT,column_name TEXT,data_type TEXT,ordinal INTEGER);
    CREATE TABLE issue(item_id TEXT,category TEXT,detail TEXT);
    ''')
    for a in manifest:
        catalog.execute('INSERT INTO asset VALUES(?,?,?,?,?,?,?)', (a['id'],a['path'],a['domain'],a['size'],a['sha256'],json.dumps(a.get('source_claims',[]),ensure_ascii=False),'unverified'))
    items = raw.execute('SELECT id,asset_id,member,kind,table_name,row_count,status,error FROM item').fetchall()
    colmap = {}
    for table, col, typ in raw.execute("SELECT table_name,column_name,data_type FROM information_schema.columns WHERE table_name LIKE 'raw_%' ORDER BY table_name,ordinal_position").fetchall():
        colmap.setdefault(table,[]).append({'name':col,'type':typ})
    issues = []
    for i in items:
        ident,asset,member,kind,table,n,status,detail=i
        catalog.execute('INSERT INTO item VALUES(?,?,?,?,?,?,?,?,?)', (*i,json.dumps(colmap.get(table,[]),ensure_ascii=False)))
        catalog.executemany('INSERT INTO field_profile VALUES(?,?,?,?)',[(ident,col['name'],col['type'],j) for j,col in enumerate(colmap.get(table,[]),1)])
        if status in ('raw_rows_imported','binary_preserved','error','unsupported_format','no_extractable_text') or (detail and status != 'duplicate_content'):
            issues.append((ident,status,detail or 'Requires format-specific review'))
        if kind == '.pdf':
            text = raw.execute('SELECT length(trim(content)) FROM document WHERE item_id=?',[ident]).fetchone()
            if not text or not text[0]: issues.append((ident,'pdf_no_text','No extracted text, OCR not performed'))
        if kind == '.pdf' and next((a['size'] for a in manifest if a['id']==asset),99999)<1024:
            issues.append((ident,'small_pdf','Source asset under 1024 bytes, inspect original content'))
        if member == asset and kind in ('.pdf','.csv','.xlsx','.zip','.7z','.gz'):
            path=ROOT / next(a['path'] for a in manifest if a['id']==asset)
            with path.open('rb') as f: header=f.read(1024).lstrip()
            if kind == '.pdf' and not header.startswith(b'%PDF-'):
                issues.append((ident,'invalid_pdf_signature','File does not start with a PDF signature; inspect original'))
            if header.lower().startswith((b'<!doctype html',b'<html')):
                issues.append((ident,'html_in_data_file','File contains HTML, inspect possible download error'))
    catalog.executemany('INSERT INTO issue VALUES(?,?,?)',issues)
    catalog.commit()
    pilot = duckdb.connect(str(output/'pilot.duckdb'))
    pilot.execute('ATTACH ? AS raw (READ_ONLY)',[str(RAW)])
    pilot.execute('''CREATE TABLE dataset(id VARCHAR PRIMARY KEY,asset_id VARCHAR,member VARCHAR,raw_table VARCHAR,description VARCHAR,source_sha256 VARCHAR,source_status VARCHAR);
      CREATE TABLE observation(dataset_id VARCHAR,entity_namespace VARCHAR,entity_code VARCHAR,entity_label VARCHAR,indicator VARCHAR,period VARCHAR,frequency VARCHAR,value_raw VARCHAR,value_num DOUBLE,unit VARCHAR,dimensions JSON,source_flag VARCHAR,missing_reason VARCHAR,source_key JSON);''')
    tables={}
    for name,(member,description) in PILOTS.items():
        found=raw.execute('SELECT asset_id,table_name FROM item WHERE member=?',[member]).fetchall()
        if len(found)!=1 or not found[0][1]: raise ValueError('Missing unique pilot table '+member)
        asset,table=found[0]; tables[name]=table
        digest=next(a['sha256'] for a in manifest if a['id']==asset)
        pilot.execute('INSERT INTO dataset VALUES (?,?,?,?,?,?,?)',[name,asset,member,table,description,digest,'source and license unverified'])
    t=tables['population']
    pilot.execute(f'''INSERT INTO observation SELECT 'population','WPP LocID',LocID,Location,'WPP.PopTotal',Time,'annual',PopTotal,try_cast(PopTotal AS DOUBLE),'source unit to verify',
      json_object('variant',Variant,'loc_type',LocTypeName,'iso3',ISO3_code,'notes',Notes),NULL,NULL,json_object('LocID',LocID,'Time',Time,'VarID',VarID) FROM raw.main.{t}''')
    t=tables['trade']
    pilot.execute(f'''INSERT INTO observation SELECT 'trade','UNCTAD economy',Economy,"Economy Label",'UNCTAD.ICT.goods.value',Year,'annual',"Millions of US$ at current prices",try_cast("Millions of US$ at current prices" AS DOUBLE),'million current USD',
      json_object('partner_code',Partner,'partner_label',"Partner Label",'flow_code',Flow,'flow_label',"Flow Label",'category_code',IctGoodsCategory,'category_label',"IctGoodsCategory Label"),"Millions of US$ at current prices Footnote","Millions of US$ at current prices Missing value",
      json_object('year',Year,'economy',Economy,'partner',Partner,'flow',Flow,'category',IctGoodsCategory) FROM raw.main.{t} WHERE Economy='156' AND Year IN ('2020','2021','2022')''')
    t=tables['electricity']
    pilot.execute(f'''INSERT INTO observation SELECT 'electricity','source ISO3',"ISO 3 code",Area,'Ember.generation',Date,'monthly',"Generation (TWh)",try_cast("Generation (TWh)" AS DOUBLE),'TWh',
      json_object('area_type',"Area type",'electricity_source',"Electricity source",'aggregated',"Is aggregated source"),NULL,NULL,
      json_object('area',Area,'date',Date,'electricity_source',"Electricity source",'area_type',"Area type") FROM raw.main.{t} WHERE "ISO 3 code"='CHN' AND substring(Date,1,4) IN ('2020','2021','2022')''')
    stats=pilot.execute('SELECT dataset_id,count(*),count(value_num),count(*)-count(value_num) FROM observation GROUP BY dataset_id ORDER BY dataset_id').fetchall()
    pilot.close()
    report={'assets':len(manifest),'items':len(items),'raw_tables':len(colmap),'issues':len(issues),'pilot_counts':stats,'source_license':'unverified','limitations':['Catalog groups files by existing domain and original asset, not verified publisher datasets','Pilot values are research samples and are not approved for publication','Source keys are preserved but not asserted unique','No entity harmonization or unit conversion','Raw trade population and electricity data are not independently verified']}
    (output/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    catalog.close();raw.close()
    return report

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    print(json.dumps(build(args.output),ensure_ascii=False,indent=2))
