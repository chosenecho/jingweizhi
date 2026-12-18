"""Stage only observation-backed, explicitly licensed WDI series for the research build."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

RAW = Path('evidence/sources/validation-wdi.zip')
BASE = Path('work/phase9-world/site')
OUT = Path('work/phase10-world')
# original national catalogue domain, indicator, readable name, published unit
SELECTION = """2 SP.RUR.TOTL 农村人口 人
2 SP.RUR.TOTL.ZG 农村人口年增长率 %
2 SP.POP.0014.TO 0至14岁人口 人
2 SP.POP.1564.TO 15至64岁人口 人
2 SP.POP.65UP.TO 65岁及以上人口 人
2 SP.POP.DPND.OL 老年抚养比 %
2 SP.POP.DPND.YG 少年儿童抚养比 %
2 SP.POP.TOTL.FE.ZS 女性人口占比 %
2 SL.TLF.CACT.ZS 15岁及以上劳动参与率·ILO模型 %
2 SP.DYN.LE00.FE.IN 女性出生时预期寿命 年
2 SP.DYN.LE00.MA.IN 男性出生时预期寿命 年
11 NY.GDP.MKTP.KD 实际GDP 2015年不变价美元
11 NY.GDP.PCAP.KD.ZG 人均GDP实际增长率 %
11 NE.CON.PRVT.CD 居民及服务住户非营利机构最终消费支出 当年美元
11 NE.GDI.FTOT.CD 固定资本形成总额 当年美元
11 NE.GDI.FTOT.KD.ZG 固定资本形成总额实际增长率 %
10 NE.RSB.GNFS.CD 货物和服务贸易差额 当年美元
10 NE.EXP.GNFS.KD.ZG 货物和服务出口实际增长率 %
10 NE.IMP.GNFS.KD.ZG 货物和服务进口实际增长率 %
10 TX.VAL.MRCH.WL.CD 商品出口额·报告经济体 当年美元
10 TM.VAL.MRCH.WL.CD 商品进口额·报告经济体 当年美元
8 NV.IND.MANF.KD 制造业实际增加值 2015年不变价美元
8 NV.IND.TOTL.KD 工业实际增加值·含建筑 2015年不变价美元
8 NV.IND.TOTL.KD.ZG 工业增加值实际增长率·含建筑 %
8 NV.MNF.CHEM.ZS.UN 化学品占制造业增加值 %
8 NV.MNF.FBTO.ZS.UN 食品饮料烟草占制造业增加值 %
8 NV.MNF.MTRN.ZS.UN 机械和运输设备占制造业增加值 %
8 NV.MNF.TXTL.ZS.UN 纺织服装占制造业增加值 %
8 TM.VAL.MANF.ZS.UN 制成品占商品进口 %
8 SL.IND.EMPL.FE.ZS 工业就业占女性就业·ILO模型 %
8 SL.IND.EMPL.MA.ZS 工业就业占男性就业·ILO模型 %
12 TX.MNF.TECH.ZS.UN 中高技术产品占制成品出口 %
12 BX.GSR.CCIS.CD 信息通信服务出口额·国际收支 当年美元
12 IP.TMK.RSCT 居民商标申请计数 件
12 IP.TMK.NRCT 非居民商标申请计数 件
12 SE.ADT.LITR.ZS 15岁及以上人口识字率 %
12 SE.TER.ENRL.TC.ZS 高等教育生师比 学生数/教师
12 SE.XPD.TERT.ZS 高等教育支出占政府教育支出 %
7 EG.USE.COMM.FO.ZS 化石燃料占能源消费 %
7 EG.USE.COMM.CL.ZS 替代能源及核能占能源使用量 %
7 EG.USE.CRNW.ZS 可燃可再生能源及废弃物占能源使用量 %
7 EG.USE.COMM.GD.PP.KD 单位GDP能源使用量 千克油当量/千不变价2021国际元
7 EG.GDP.PUSE.KO.PP.KD 单位能源使用产出 2021年不变价国际元/千克油当量
9 NV.AGR.TOTL.KD 农林渔业实际增加值 2015年不变价美元
9 NV.AGR.TOTL.KD.ZG 农林渔业增加值实际增速 %
9 AG.LND.AGRI.K2 农业用地面积 平方公里
9 AG.LND.CREL.HA 谷物种植面积 公顷
9 AG.LND.CROP.ZS 永久性作物用地占土地面积 %
9 AG.CON.FERT.ZS 每公顷耕地化肥消费 千克/公顷
12 IT.CEL.SETS 移动蜂窝电话订阅总数 个
12 IT.NET.BBND 固定宽带订阅总数 个
12 IT.NET.USER.FE.ZS 女性互联网使用率 %
12 IT.NET.USER.MA.ZS 男性互联网使用率 %
14 SH.H2O.BASW.RU.ZS 农村基本饮水服务覆盖率 %
14 SH.H2O.BASW.UR.ZS 城市基本饮水服务覆盖率 %
14 SH.STA.BASS.RU.ZS 农村基本卫生设施覆盖率 %
14 SH.STA.BASS.UR.ZS 城市基本卫生设施覆盖率 %"""


def read_js(file):
    return json.loads(file.read_text('utf-8-sig').split('=',1)[1].strip().rstrip(';'))


def extract():
    world=read_js(BASE/'nations.js')
    ref=world['metrics']['NY.GDP.MKTP.CD']
    with RAW.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==ref['sha']
    selected={}
    for line in SELECTION.splitlines():
        domain, key, name, unit = line.split()
        assert key not in selected and key not in world['metrics'],key
        selected[key]=dict(id=key,domain=int(domain),label=name,unit=unit,values=[])
    with ZipFile(RAW) as z:
        def read(name):
            with z.open(name) as f:
                yield from csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''))
        definitions=read('WDISeries.csv')
        header=next(definitions)
        for fields in definitions:
            if not fields or fields[0] not in selected:
                continue
            rec=dict(zip(header,fields))
            k=fields[0]
            assert rec['License Type']=='CC BY-4.0' and rec['Periodicity']=='Annual',(k,rec['License Type'],rec['Periodicity'])
            selected[k].update({field:ref[field] for field in ['release','sha','terms','terms_url','url','file','source']})
            selected[k].update(en=rec['Indicator Name'],description=rec['Long definition'] or rec['Short definition'],
                               provider=rec['Source'],doc=ref['doc'].rsplit('/',1)[0]+'/'+k,doc_sha=None)
        flags={}
        for line in read('WDIfootnote.csv'):
            if line and line[1] in selected and line[0] in world['ent']:
                flags.setdefault((line[0],line[1],line[2][-4:]),[]).append(line[3])
        observations=read('WDICSV.csv')
        header=next(observations)
        years={str(y):header.index(str(y)) for y in range(2021,2026)}
        for line in observations:
            if not line or line[3] not in selected or line[1] not in world['ent']:
                continue
            iso,k=line[1],line[3]
            for year,i in years.items():
                if line[i]:
                    val=float(line[i])
                    assert math.isfinite(val)
                    selected[k]['values'].append([iso,int(year),val,' · '.join(flags.get((iso,k,year),[]))])
    assert all(x.get('en') for x in selected.values())
    empty=[k for k,x in selected.items() if not x['values']]
    print('no data',empty)
    out=[x for x in selected.values() if x['values']]
    print(len(out),sum(len(x['values']) for x in out))
    (OUT/'wdi.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf8')


if __name__=='__main__':
    extract()
