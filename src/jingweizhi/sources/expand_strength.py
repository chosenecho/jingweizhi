"""Expand country browsing from licensed, locally locked source releases."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import argparse,csv,json,hashlib
from pathlib import Path
from src.jingweizhi.indicators.build import parse
from src.jingweizhi.world.bulk_wdi import wdi

GROUPS={
0:'SP.POP.GROW EN.POP.DNST SP.POP.0014.TO.ZS SP.POP.DPND SP.DYN.LE00.IN SP.DYN.TFRT.IN SM.POP.NETM SL.TLF.TOTL.IN SL.UEM.TOTL.ZS SM.POP.TOTL SH.MED.PHYS.ZS SH.MED.BEDS.ZS SH.XPD.CHEX.GD.ZS',
1:'TX.VAL.MRCH.CD.WT TM.VAL.MRCH.CD.WT NE.TRD.GNFS.ZS BN.CAB.XOKA.GD.ZS NY.GDP.MKTP.KD.ZG NY.GDP.PCAP.PP.KD FP.CPI.TOTL.ZG NE.GDI.FTOT.ZS NY.GNS.ICTR.ZS GC.TAX.TOTL.GD.ZS GC.DOD.TOTL.GD.ZS FI.RES.TOTL.MO BX.KLT.DINV.WD.GD.ZS DC.ODA.TOTL.CD DT.ODA.ODAT.CD CM.MKT.LCAP.GD.ZS',
2:'NV.IND.TOTL.ZS NV.IND.MANF.KD.ZG SL.IND.EMPL.ZS NV.MNF.TECH.ZS.UN TX.VAL.MANF.ZS.UN TX.VAL.TECH.MF.ZS NV.IND.EMPL.KD',
3:'IP.PAT.NRES IP.JRN.ARTC.SC IP.IDS.RSCT IP.IDS.NRCT TX.VAL.ICTG.ZS.UN BX.GSR.CCIS.ZS SE.SEC.ENRR',
5:'AG.SRF.TOTL.K2 AG.LND.FRST.K2 EG.USE.ELEC.KH.PC EG.FEC.RNEW.ZS EG.EGY.PRIM.PP.KD ER.H2O.INTR.K3 ER.H2O.INTR.PC ER.H2O.FWTL.K3 ER.H2O.FWST.ZS TX.VAL.FUEL.ZS.UN TM.VAL.FUEL.ZS.UN TX.VAL.MMTL.ZS.UN TM.VAL.MMTL.ZS.UN EN.GHG.ALL.MT.CE.AR5',
6:'AG.LND.ARBL.HA.PC AG.LND.AGRI.ZS AG.YLD.CREL.KG AG.PRD.FOOD.XD AG.PRD.CROP.XD AG.PRD.LVSK.XD ER.FSH.PROD.MT ER.FSH.AQUA.MT ER.FSH.CAPT.MT AG.LND.IRIG.AG.ZS NV.AGR.EMPL.KD ER.H2O.FWAG.ZS TM.VAL.FOOD.ZS.UN TX.VAL.FOOD.ZS.UN',
7:'IS.RRS.GOOD.MT.K6 IS.RRS.PASG.KM IS.SHP.GOOD.TU IS.SHP.GCNW.XQ IS.AIR.PSGR IS.AIR.GOOD.MT.K1 IS.AIR.DPRT IT.CEL.SETS.P2 IT.MLT.MAIN.P2 EG.ELC.LOSS.ZS SH.H2O.BASW.ZS SH.H2O.SMDW.ZS SH.STA.BASS.ZS SH.STA.SMSS.ZS ITF.INFRASTRUCTURE.KM.ROAD.ROAD ITF.INFRASTRUCTURE.KM.ROAD.MOTORWAYS ITF.INFRASTRUCTURE.KM.RAIL.ELEC ITF.INFRASTRUCTURE.KM.IWW.IWW ITF.FREIGHT.TKM.ROAD ITF.FREIGHT.TKM.PIPE ITF.FREIGHT.TKM.IWW ESTAT.PORT ESTAT.AIRPASS ESTAT.AIRGO'
}
NEW=[(4,'MS.MIL.TOTL.P1','武装力量人员总数','人'),(2,'NV.IND.TOTL.CD','工业增加值·含建筑','当年美元'),(3,'TX.VAL.TECH.CD','高技术产品出口额','当年美元'),(1,'NE.GDI.TOTL.CD','资本形成总额','当年美元'),(1,'NY.GNS.ICTR.CD','国民储蓄总额','当年美元'),(1,'BX.KLT.DINV.CD.WD','外商直接投资净流入','当年美元'),(1,'BM.KLT.DINV.CD.WD','对外直接投资净流出','当年美元'),(6,'AG.LND.ARBL.HA','耕地面积','公顷'),(6,'NV.AGR.TOTL.CD','农林渔业增加值','当年美元'),(1,'NV.SRV.TOTL.CD','服务业增加值','当年美元')]

def expand(site):
 world=parse(site/'nations.js');p=PROJECT_ROOT/'data/curated/strength-extra.json';extra=json.loads(p.read_text('utf8'))
 selection={k:(8,label,unit) for d,k,label,unit in NEW if k not in world['metrics']}
 audit=[];items=list(wdi(world['ent'],audit,selection=selection))
 for item in items:
  extra=[e for e in extra if e['id']!=item['id']];extra.append(item)
 ember=(WORKSPACE_ROOT / 'research/expansion/ember_gen.raw');meta=json.loads(ember.with_suffix('.meta.json').read_text('utf8'))
 assert hashlib.sha256(ember.read_bytes()).hexdigest()==meta['sha256']
 base=next(e for e in extra if e['id']=='EMBER.GEN.TWH')
 fuels={'Solar':'太阳能','Wind':'风能','Hydro':'水电','Nuclear':'核能','Coal':'煤炭','Gas':'天然气','Bioenergy':'生物质','Other Fossil':'其他化石燃料','Other Renewables':'其他可再生能源'}
 raw=list(csv.DictReader(ember.open(encoding='utf-8-sig')))
 for fuel,label in fuels.items():
  values=[]
  for r in raw:
   if r['Area type']!='Country or economy' or r['Electricity source']!=fuel or r['ISO 3 code'] not in world['ent'] or not 2021<=int(r['Year'])<=2025 or not r['Generation (TWh)']:continue
   values.append([r['ISO 3 code'],int(r['Year']),float(r['Generation (TWh)']),'Ember 分能源发电量，保留原始值和修订，缺失不补零。'])
  if not values:continue
  key='EMBER.GEN.'+fuel.upper().replace(' ','_')
  item={**base,'id':key,'label':label+'发电量','en':fuel+' electricity generation','description':'按 Ember 能源分类的年度发电量，单位TWh。不同分类存在汇总层级，不能与总量重复相加。仅使用独立燃料分类。年份2021—2025，最新年因国家不同。','values':values}
  extra=[e for e in extra if e['id']!=key];extra.append(item)
 p.write_text(json.dumps(extra,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 extensions=[]
 for d,keys in GROUPS.items():
  for key in keys.split():
   assert key in world['metrics'],key
   extensions.append([d,key,world['metrics'][key]['label']])
 extensions.extend([d,k,label] for d,k,label,u in NEW if k in world['metrics'] or any(e['id']==k for e in extra))
 extensions.extend([5,e['id'],e['label']] for e in extra if e['id'].startswith('EMBER.GEN.') and e['id']!='EMBER.GEN.TWH')
 (PROJECT_ROOT/'data/curated/strength-extensions.json').write_text(json.dumps(extensions,ensure_ascii=False,indent=2),encoding='utf8')
 (WORKSPACE_ROOT / 'research/expansion/strength-expansion-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
 print('Extension metrics',len(extensions),'new series',len(items),'new observations',sum(len(i['values']) for i in items))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('site',type=Path);expand(p.parse_args().site)
