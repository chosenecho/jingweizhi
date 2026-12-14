"""Indonesia: versioned extracts, source annotations and deterministic offline build."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
sources, sections, series, cases = [], [], [], []
BPS = "印度尼西亚中央统计局（BPS）"
IDR = "十亿印尼盾"
USD = "百万美元"
BOE = "千桶油当量"
GWH = "吉瓦时"


def src(key,org,title,date,url,digest=None):
    sources.append(dict(id=key,org=org,title=title,url=url,released=date,sha256=digest,
                        terms="仅摘录公开统计事实并译注。原文、图片和表格版式未转载。"))


def add(d,name,unit,source,loc,values,note,*,period="自然年",start=2021,kind="公布值",refs=None):
    row=dict(domain=d,name=name,unit=unit,period=period,kind=kind,source=source,locator=loc,
             values={str(y):v for y,v in enumerate(values,start) if v is not None},note=note)
    if refs:
        row["refs"]={str(k):v if isinstance(v,dict) else {"source":v} for k,v in refs.items()}
    series.append(row)


def section(d,text,limit,refs):
    sections.append(dict(domain=d,text=text,limit=limit,sources=refs.split()))


def case(name,date,text,limit,refs):
    cases.append(dict(name=name,date=date,text=text,limit=limit,sources=refs.split()))


src("heesi","印度尼西亚能源与矿产资源部（ESDM）",
    "Handbook of Energy and Economic Statistics of Indonesia 2025","2026-08 发布文件",
    "https://www.esdm.go.id/assets/media/content/content-handbook-of-energy-and-economic-statistics-of-indonesia-2025.pdf",
    "7e4a75eb00b99208f3004b8b934b6cb304241699f6ffe97526f938c1738fdec2")
src("budget","印度尼西亚财政部","Buku II · Nota Keuangan beserta RAPBN Tahun Anggaran 2026",
    "2025-08 预算草案及附表",
    "https://media.kemenkeu.go.id/getmedia/0d55974c-45ad-48f4-8db3-3804b37d195e/Buku-II-Nota-Keuangan-RAPBN-TA-2026.pdf?ext=.pdf",
    "c3dcacf1caa70d6d9de159b450f3afbd20da13637317be3b13cb98cd99b8ab0d")


def rev(*years):
    return {y:{"kind":"修订值"} for y in years}


for name,unit,field,nums in [
    ("全国人口","千人","Population",[272683,275774,278696,281604,284439]),
    ("全国家庭户数","千户","Household",[70048,70842,71592,72339,73068]),
]:
    add(2,name,unit,"heesi","表 1.4 · "+field,nums,"手册转引 BPS 年度人口与住户数据，非逐年普查。",period="年度人口统计")
add(1,"全国陆地面积","平方公里","heesi","印刷页 xi · Land Area",[1892410.09],
    "手册列示的 2025 年概况，不含海域。",start=2025)
for d,name,field,nums in [
    (11,"国内生产总值","GDP",[11120060,11710223,12301453,12920532,13580525]),
    (11,"私人消费","Private Consumption",[5896662,6187944,6486704,6806893,7145802]),
    (11,"政府消费","Government Consumption",[911320,871026,897299,957999,981991]),
    (11,"固定资本形成","Fixed Capital Formation",[3549219,3686574,3825222,4001693,4205397]),
    (10,"货物与服务出口","Export of Goods and Services",[2458849,2857958,2907273,3106474,3324995]),
    (10,"货物与服务进口","Import of Goods and Services",[2105117,2420794,2390682,2585472,2708775]),
]:
    add(d,name+"（2010 年不变价）",IDR,"heesi","表 1.2 · "+field,nums,
        "BPS 国民账户支出法，手册标明 2022 至 2024 年经过修订。",refs=rev(2022,2023,2024))
add(11,"名义国内生产总值",IDR,"heesi","表 1.2 · GDP Nominal",
    [16976751,19588460,20892312,22138991,23821104],"BPS 当年价格。",refs=rev(2022,2023,2024))
for d,name,field,nums in [
    (10,"商品出口额","Export",[231710,292187,259528,266529,282909]),
    (10,"商品进口额","Import",[196223,237935,223108,235200,241857]),
    (15,"经常账户差额","Current Account",[3511,13215,-2042,-8583,-1454]),
    (15,"资本和金融账户差额","Capital and Financial Account",[12572,-8681,9874,17981,-4193]),
    (15,"国际收支总差额","Overall Balance",[16083,4535,7832,9397,-5647]),
]:
    add(d,name,USD,"heesi","表 1.5 · "+field,nums,
        "BPS 货物贸易口径，不包括服务。" if d==10 else "手册转引印尼央行国际收支表，负数表示逆差或净流出。",
        refs=rev(2021,2022,2023,2024) if d==10 else rev(2024))
add(11,"印尼盾对美元汇率","印尼盾/美元","heesi","表 1.5 · Exchange Rate",
    [14269,15731,15416,16162,16782],"手册列示的央行年度汇率，未用于年内流量折算。",refs=rev(2024))
for name,field,nums in [
    ("能源部门温室气体排放","1",[621031,738167,758993,804127,829883]),
    ("能源工业燃烧排放","1.A.1",[330578,315576,307458,343374,353247]),
    ("制造与建筑燃烧排放","1.A.2",[90492,208886,231341,235947,248607]),
    ("交通燃烧排放","1.A.3",[142979,157280,161305,164441,168649]),
    ("其他部门燃烧排放","1.A.4",[34311,34934,35011,36054,32960]),
    ("燃料逸散排放","1.B",[22672,21490,23879,24311,26420]),
]:
    add(1,name,"千吨二氧化碳当量","heesi",f"第 7 章 · 印刷页 132–133 · {field}",nums,
        "按 IPCC 第五次评估的全球增温潜势换算，限能源相关排放。2025 年尚待环境部门核验。",
        refs={2025:{"kind":"待核验初值"}})
for name,unit,field,nums in [
    ("商品能源一次供应量",BOE,"Primary Energy Supply",[1536951,1825003,1853281,1991510,2078491]),
    ("商品能源终端消费量",BOE,"Final Energy Consumption",[894051,1173887,1256049,1335742,1387112]),
    ("人均终端商品能源消费量","桶油当量/人","Final Energy Consumption per Capita",[3.28,4.26,4.51,4.74,4.88]),
]:
    add(7,name,unit,"heesi","表 1.1 · "+field,nums,"限商品能源，不含传统生物质。",refs=rev(2024))
for name,field,nums in [
    ("石油","Oil",[32.10,30.39,29.91,28.82,28.11]),
    ("煤炭","Coal",[36.36,40.86,39.69,40.36,41.04]),
    ("天然气","Gas",[19.71,16.89,17.11,16.16,15.13]),
    ("新能源与可再生能源","New Renewable Energy",[11.83,11.86,13.29,14.65,15.71]),
]:
    add(7,"一次能源供应中"+name+"占比","%","heesi","表 1.6 · "+field,nums,
        "分母剔除传统生物质。石油含原油、油品及液化石油气。")
for d,name,field,nums in [
    (7,"煤炭产量","Production",[613990256,687432384,775181855,836131585,817478697]),
    (10,"煤炭出口量","Export",[435217208,465335605,518045831,555335800,522560236]),
    (10,"煤炭进口量","Import",[14524132,12396727,14457536,20886425,26081210]),
]:
    add(d,name,"吨","heesi","表 6.1.2 · "+field,nums,"国内生产按动力煤统计，进出口与国内销售未作库存调整。",
        refs=rev(2024) if d==7 else None)
for d,name,field,nums in [
    (7,"煤炭国内销售量","Total",[133043362,215813240,212867547,232598100,246880000]),
    (7,"售予电厂的煤炭","Power Plant",[112133733,129226621,121197161,133464100,141400000]),
    (8,"售予钢铁与冶金业的煤炭","Iron, Steel & Metallurgy",[11393020,49375407,60111682,69524500,76300000]),
]:
    add(d,name,"吨","heesi","表 6.1.4 · "+field,nums,
        "按国内买方行业分类的销售量，不能直接等同于行业实际消耗量。",refs=rev(2024))
for d,name,field,nums in [
    (7,"全国用电量","Grand Total",[314123,340642,369722,409605,455001]),
    (7,"国家电力公司总售电量","PLN Total",[257634,273761,288436,306219,317692]),
    (7,"国家电力公司居民售电量","PLN Household",[115370,116095,122340,130433,134564]),
    (7,"国家电力公司商业售电量","PLN Commercial",[44124,50188,56726,61577,65437]),
    (8,"国家电力公司工业售电量","PLN Industry",[80904,88483,88588,92196,95103]),
    (7,"国家电力公司体系外用电量","Non PLN Total",[56489,66881,81286,103386,137309]),
    (8,"国家电力公司体系外工业用电量","Non PLN Industry",[56406,66787,81185,103273,137174]),
]:
    add(d,name,GWH,"heesi","表 6.4.4 · "+field,nums,
        "PLN 包含其巴淡岛子公司。体系外按 Non PLN 分类，不能等同于离网。工业分类范围大于制造业。")
add(4,"公共电动汽车充电站交易电量",GWH,"heesi","表 6.4.5 · Transaction of SPKLU",
    [0.07,0.37,2.21,8.35,46.69],"PLN 及合作伙伴的公共充电站，不含全部住宅充电。")
for name,field,nums in [
    ("生物柴油产量","Production",[10240,11836,13151,13929,15654]),
    ("生物柴油国内用量","Domestic",[9294,10449,12290,13158,14941]),
]:
    add(8,name,"百万升","heesi","表 6.6.2 · Biodiesel · "+field,nums,
        "原表的 1,000 千升等于 1 百万升。产量与国内用量不含库存变化的解释。")

src("lkpp","印度尼西亚财政部","Menkeu Apresiasi Capaian Opini WTP LKPP 2025 di Tengah Berbagai Tantangan","2026-07-14",
    "https://www.kemenkeu.go.id/informasi-publik/publikasi/siaran-pers/Menkeu-Apresiasi-Capaian-Opini")
for name,field,nums in [
    ("国家预算收入","Pendapatan Negara",[2011347.1,2635843,2783929.7,2850605.2,2765130]),
    ("税收收入","Penerimaan Perpajakan",[1547841.1,2034552.4,2154208.2,2231839.8,2218170]),
    ("非税收入","Penerimaan Negara Bukan Pajak",[458493,595594.6,612537.3,584378.1,541530]),
    ("国家预算接受赠款","Penerimaan Hibah",[5013,5696.1,17184.2,34387.4,5430]),
    ("国家预算支出","Belanja Negara",[2786411.4,3096262.7,3121217.2,3359766.7,3435460]),
    ("中央政府支出","Belanja Pemerintah Pusat",[2000703.8,2280027.9,2239786.7,2496223.9,2586420]),
    ("对地方转移支付","Transfer ke Daerah",[785707.6,816234.8,881430.5,863542.8,849040]),
    ("国家预算收支差额","Surplus / Defisit Anggaran",[-775064.3,-460419.7,-337287.6,-509161.5,-670340]),
]:
    add(11,name,IDR,"budget","附表 2 · LKPP · "+field,nums,
        "2021–2024 年取决算栏，2025 年由财政部审计后公布的万亿印尼盾乘千换算。财政部列报差额含舍入差。",
        period="财政年度",kind="决算值",refs={2025:{"source":"lkpp","locator":"Laporan Realisasi APBN TA 2025 · "+field}})
for d,name,field,nums in [
    (1,"环境保护","5",[13996.1,12805.9,13512.9,14536.1,8383.4]),
    (2,"住房与公共设施","6",[30621.5,25071.8,38073.6,48104.1,19234.8]),
    (13,"国防","2",[125798.9,150276.9,171480.9,190271.1,245236.5]),
    (14,"社会保护","11",[272675.2,267699.1,242348.8,258287.6,272879.5]),
    (14,"卫生","7",[211328.8,124469.6,98406.4,99345.8,124682.2]),
]:
    add(d,"中央政府"+name+"功能支出",IDR,"budget","附表 4 · Kode "+field,nums,
        "2021–2024 年为 LKPP 决算，2025 年仅为次年预算草案中的 Outlook 展望数，不能用于核算决算占比。",
        period="财政年度",kind="决算值",refs={2025:{"kind":"展望值"}})

def press(key,title,date,tail):
    src(key,BPS,title,date,"https://www.bps.go.id/id/pressrelease/"+date.replace("-","/")+"/"+tail)


press("t21","Perkembangan Pariwisata dan Transportasi Nasional · Desember 2021","2022-02-02","1869")
press("t22","Perkembangan Pariwisata dan Transportasi Nasional · Desember 2022","2023-02-01",
      "1974/in-december-2022--international-visitor-arrivals-to-indonesia-reached-895-12-thousand-visits-and-the-number-of-international-air-transport-passengers-in-december-2022-increased-by-14-87-percent.html")
press("t23","Perkembangan Transportasi Nasional · Desember 2023","2024-02-01",
      "2359/the-number-of-domestic-sea-transport-passengers-departing-in-december-2023-increased-by-17-75-percent-compared-to-november-2023.html")
press("t24","Perkembangan Transportasi Nasional · Desember 2024","2025-02-03","2405/perkembangan-transportasi.html")
press("t25","Perkembangan Transportasi Indonesia · Desember 2025","2026-02-02",
      "2544/penumpang-angkutan-laut-domestik-pada-desember-2025-naik-21-69-persen-.html")
press("t26","Perkembangan Transportasi Indonesia · Juli 2026","2026-09-01","2614/perkembangan-transportasi.html")
for d,name,field,nums,rate in [
    (3,"铁路发送旅客","kereta · penumpang",[149.8,277.1,371.5,504.6,549.9],7.85),
    (3,"铁路货运量","kereta · barang",[53.4,61.9,67.2,73.5,74.1],-0.71),
    (5,"国内海运发送旅客","laut domestik · penumpang",[15.0,17.8,19.9,25.9,30.5],2.50),
    (5,"国内海运货运量","laut domestik · barang",[313,320.6,351,379.2,508.4],4.72),
    (6,"国内航班发送旅客","udara · domestik",[30.1,52.6,62.7,63.7,59.8],-3.35),
    (6,"国际航班发送旅客","udara · internasional",[0.6279,7.1,15.6,19.0,20.5],-0.74),
]:
    add(d,name,"百万人次" if "旅客" in name else "百万吨","t25","摘要 · Januari–Desember · "+field,nums,
        "逐期 12 月公报当年累计值。跨版统计范围或基数可能变化，不用相邻快照直接反推官方同比。",
        refs={y:"t"+str(y)[2:] for y in range(2021,2025)})
    add(d,"前七个月"+name+"同比","%","t26","摘要 · Januari–Juli · "+field,[rate],
        "同版公报累计同比。",start=2026,period="1–7 月同比")
add(5,"前七个月河湖及渡运客流同比","%","t26","摘要 · sungai, danau, dan penyeberangan · Januari–Juli",
    [7.16],"与海运客流分开统计。",start=2026,period="1–7 月同比")
src("bpjt","印度尼西亚收费公路管理局（BPJT）","Laporan Badan Pengatur Jalan Tol 2024","2024 年报",
    "https://bpjt.pu.go.id/wp-content/uploads/FINAL-LAPORAN-BADAN-PENGATUR-JALAN-TOL-2024_compressed.pdf")
src("tol","印度尼西亚旅游部（引公共工程部）",
    "KemenPU Siapkan Infrastruktur untuk Dukung Libur Natal dan Tahun Baru 2025/2026","2025-12 假期准备通报",
    "https://www.indonesia.travel/id/id/news-update/nataru-kemenpu")
add(4,"收费公路里程","公里","bpjt","PDF 第 69 页 · A.1",[2457,2599,2816,3020,3115.981],
    "2021–2024 年为同版年报长度，2025 年为 12 月运营长度，核对时点和完工范围有差异。",
    period="年末或 12 月",refs={2025:{"source":"tol","locator":"Berdasarkan data KemenPU 段","kind":"部委转引"}})
add(4,"收费公路车道里程","车道公里","bpjt","PDF 第 69 页 · A.2",[11140,11755,12703,13479],
    "长度按车道数折算。",period="年度统计")
add(4,"收费公路日均交易量","百万笔/日","bpjt","PDF 第 69 页 · A.3",[3.59,4.5,4.97,5.06],
    "计费交易笔数，同一车辆可以产生多笔交易。",period="全年日均")
add(4,"非收费国道里程","公里","tol","Berdasarkan data KemenPU 段",[47603.39],
    "只计不收费的国家级道路，不含地方道路。",start=2025,period="12 月",kind="部委转引")
press("p22","Luas Panen dan Produksi Padi di Indonesia 2022","2023-03-01",
      "2036/pada-2022--luas-panen-padi-mencapai-sekitar-10-45-juta-hektar-dengan-produksi-sebesar-54-75-juta-ton-gkg")
press("p23","Luas Panen dan Produksi Padi di Indonesia 2023","2024-03-01",
      "2375/pada-2023-luas-panen-padi-mencapai-sekitar-10-21-juta-hektare-dengan-produksi-padi-sebesar-53-98-juta-ton-gabah-kering-giling-gkg-.html")
press("p25","Luas Panen dan Produksi Padi di Indonesia 2025 (Angka Tetap)","2026-02-02","2545/luas-panen-dan-produksi-padi.html")
for name,unit,field,nums in [
    ("水稻收获面积","百万公顷","Luas panen padi",[10.41,10.45,10.21,10.05,11.32]),
    ("可碾磨干稻谷产量","百万吨","Produksi padi · GKG",[54.42,54.75,53.98,53.14,60.21]),
    ("折算居民食用大米产量","百万吨","Produksi beras",[31.36,31.54,31.10,30.62,34.69]),
]:
    add(9,name,unit,"p25","年度公报摘要 · "+field,nums,
        "BPS 全年统计。GKG 是碾磨前的干稻谷，大米按居民食用口径折算。两项不能相加。",
        refs={2021:"p22",2022:"p22",2023:"p23"})
add(9,"收获时稻谷产量","百万吨","p25","Produksi padi · GKP",[63.51,71.95],
    "收获时 GKP 口径，与可碾磨干稻谷 GKG 的含水量基准不同。",start=2024)
src("net22",BPS,"Statistik Telekomunikasi Indonesia 2022","2023-08-31",
    "https://www.bps.go.id/id/publication/2023/08/31/131385d0253c6aae7c7a59fa/statistik-telekomunikasiindonesia-html")
src("net24",BPS,"Statistik Telekomunikasi Indonesia 2024","2025-08-29",
    "https://www.bps.go.id/id/publication/2025/08/29/beaa2be400eda6ce6c636ef8/statistik-telekomunikasi-indonesia-2024.html")
add(12,"居民上网比例","%","net24","摘要 · Susenas · mengakses internet",[62.10,66.48,69.21,72.78],
    "BPS 住户社会经济调查发布的个人上网比例，不用行业协会调查补齐。",refs={2021:"net22",2022:"net22"})
BI = "印度尼西亚银行（央行）"
for y,path,title in [
    (2021,"5_LPI2021_BAB3.pdf","Laporan Perekonomian Indonesia 2021 · Bab 3"),
    (2022,"LPI_2022.pdf","Laporan Perekonomian Indonesia 2022"),
    (2023,"Laporan-Keuangan-Tahunan-BI-2023-.pdf","Laporan Keuangan Tahunan Bank Indonesia Tahun 2023"),
    (2024,"LKTBI-2024.pdf","Laporan Keuangan Tahunan Bank Indonesia Tahun 2024"),
    (2025,"LPI-2025_05_Bab-3.pdf","Laporan Perekonomian Indonesia 2025 · Bab 3"),
]:
    src("bi"+str(y)[2:],BI,title,f"{y} 年度报告","https://www.bi.go.id/id/publikasi/laporan/Documents/"+path)
add(12,"印尼标准二维码支付接入商户","百万商户","bi25","PDF 第 15 页 · QRIS",
    [14.779978,22.7,30.41,35.9,42.75],"按 QRIS 接入商户统计，含社会及公共服务类别，不代表独立活跃企业数。",
    period="年末",refs={y:{"source":"bi"+str(y)[2:],"locator":f"PDF 第 {p} 页 · QRIS 商户"}
                        for y,p in [(2021,10),(2022,87),(2023,32),(2024,35)]})
src("big24","印度尼西亚地理空间信息局（BIG）","Pulau Indonesia Bertambah Jadi 17.380, Mengapa Angkanya Berubah Setiap Tahun?",
    "2024 年核查通报","https://www.big.go.id/uploads/downloads/Dokumen/Rilis_Jumlah_Pulau.pdf")
src("big25","印度尼西亚地理空间信息局（BIG）","Gazeter Republik Indonesia Unsur Rupabumi Pulau · Volume 4 Edisi Tahun 2025",
    "2026-01-12","https://sinar.big.go.id/detail/referensi/17")
add(1,"官方名录登记岛屿数","个","big24","前两段",[17374,17380,17380],
    "统计具备名称与地理记录的岛屿，2025 年按名录标准名条目计。名录修订与地貌变化均会影响数量。",
    start=2023,period="年度名录",refs={2025:{"source":"big25","locator":"2025 年卷简介末段"}})
src("water24","东努沙登加拉省政府（引 BPS 全国数据）","Proporsi Rumah Tangga dengan Air Minum Layak · §3.2.3.3",
    "2025 版地方发展规划附件","https://jdih.nttprov.go.id/dokumen/view-lampiran?id=4696")
src("water25",BPS,"Persentase Rumah Tangga yang Memiliki Akses terhadap Sumber Air Minum Layak Menurut Provinsi dan Klasifikasi Desa",
    "2025 年统计表","https://www.bps.go.id/assets/statistics-table/2/ODU0IzI%3D/persentase-rumah-tangga-yang-memiliki-akses-terhadap-sumber-air-minum-layak-menurut-provinsi-dan-klasifikasi-desa.html")
add(9,"可使用合格饮用水源的住户比例","%","water24","PDF 第 90 页 · 对比图 Indonesia 栏",[90.78,91.05,91.72,92.64,93.22],
    "按 BPS 的 layak 水源类别。早年只取对比图中的全国数据。",kind="官方转引值",
    refs={2025:{"source":"water25","locator":"INDONESIA · Perkotaan+Perdesaan","kind":"公布值"}})
for label,field,value in [("城镇","Perkotaan",97.02),("乡村","Perdesaan",87.70)]:
    add(2,label+"可使用合格饮用水源的住户比例","%","water25","INDONESIA · "+field,[value],
        "分母仅为该类地区的住户。",start=2025)
src("man22",BI,"Laporan Perekonomian Provinsi DKI Jakarta · Bab I, Perekonomian Global dan Nasional","2024-05",
    "https://www.bi.go.id/id/publikasi/laporan/lpp/Documents/Laporan%20Perekonomian%20Provinsi%20DKI%20Jakarta%20Mei%202024.pdf")
src("man25","印度尼西亚工业部","Industri Pengolahan Mendominasi Kinerja Ekonomi Nasional","2026-02-20",
    "https://sippa.kemenperin.go.id/news/post/2026/02/20/37/industri-pengolahan-mendominasi-kinerja-ekonomi-nasional")
add(8,"制造业增加值实际增速","%","man25","第 2 段 · Pertumbuhan Industri Pengolahan",[3.39,4.89,4.64,4.43,5.30],
    "工业部及央行引 BPS 全国制造业，按年同比。未用不含油气加工的子类。",
    refs={y:{"source":"man22","locator":"PDF 第 24 页 · 全国 PDB 表 Industri Pengolahan 年度列"} for y in (2021,2022)})
add(8,"制造业占国内生产总值比重","%","man25","第 1 段 · Kontribusi Industri Pengolahan",[18.67,18.98,19.07],
    "全国制造业按当年价格计算的经济占比。",start=2023)
src("pmi",BI,"Prompt Manufacturing Index (PMI) – BI Triwulan III 2026","2026-10-19",
    "https://www.bi.go.id/id/publikasi/ruang-media/news-release/Pages/sp_2823126.aspx")
src("gdp",BI,"Ekonomi Indonesia Triwulan III 2026 Tumbuh 5,47%","2026-11-05",
    "https://www.bi.go.id/id/publikasi/ruang-media/news-release/Pages/sp_2824126.aspx")
for q,index,growth,loc in [("二",51.43,5.29,"triwulan sebelumnya"),("三",52.28,5.47,"triwulan III 2026")]:
    add(8,"第"+q+"季度央行制造业指数","点","pmi","首段 · "+loc,[index],
        "PMI-BI 为扩散指数，超过 50 表示扩张。",start=2026,period="第"+q+"季度")
    add(11,"第"+q+"季度实际 GDP 同比增速","%","gdp","首段 · "+loc,[growth],
        "与上年同一季度比较。",start=2026,period="第"+q+"季度同比")
src("aid","印度尼西亚财政部融资与风险管理总局","Laporan Kinerja DJPPR 2025","2025 年绩效报告",
    "https://api-djppr.kemenkeu.go.id/web/api/v1/media/9BF6AD35-3E4D-41B1-A7F3-69A01B0E5A42")
add(15,"印尼国际发展合作基金对外赠款拨付额",IDR,"aid","表 49 下 LDKPI 绩效说明，第 164 页",[533.23],
    "全年累计，含计划表外援助。是该机构的支付额，不含全部对外发展合作资金。",start=2025,kind="执行值")
src("aceh","世界银行","Indonesia · Community-Based Settlement Rehabilitation and Reconstruction Project","2012-04-16",
    "https://documents1.worldbank.org/curated/en/778501467999084719/pdf/94079-2012Apr16-P125648-Indonesia-Community-Settlement-Rehabilitation-Box-385404B-PUBLIC.pdf")
src("csr","世界银行","Central Sulawesi Rehabilitation and Reconstruction Project · P169403, Implementation Completion and Results Report","2025 年完工报告",
    "https://documents1.worldbank.org/curated/en/099073025182022507/pdf/BOSIB-d14844de-5f9c-49e8-a3a3-159dfc74dca0.pdf")
add(14,"中苏拉威西重建项目交付住房","套","csr","结果框架 · Component 1 · Housing units constructed",[3880],
    "截至 2024 年 12 月达到项目韧性标准的累计交付数。",start=2024,period="项目期末累计")
section(1,"地理空间信息局在 2024 年核查后将岛屿总数从 17,374 调整为 17,380，2025 年版名录仍有 17,380 个标准岛名。登记需满足天然形成、四面环水且最高水位时仍露出水面等条件，核查新增与净增因此可能不同。",
        "登记变化还受侵蚀、淤积和合并影响，不能视同国土面积增加。能源排放数据不覆盖土地利用等其他排放源。","big24 big25 heesi")
section(2,"2025 年手册列出约 2.844 亿人、7,307 万户。全国统计局的住户数据表明，城镇可使用合格饮用水源的住户占 97.02%，乡村占 87.70%，两者相差 9.32 个百分点。全国平均值容易掩盖城乡差异。",
        "家庭户与人口是不同统计单位。水源分类没有说明供水是否全天连续、每次检测都合格。","heesi water25")
section(3,"统计局发布的铁路全年旅客发送量从 2021 年的 1.498 亿人次回升至 2025 年的 5.499 亿人次。2026 年前七个月客流继续同比增长 7.85%，同期货运量下降 0.71%，两者走势已出现分化。",
        "逐年摘录当年 12 月公报，2024 年报道的同比与此前公报的 2023 年旅客基数不完全一致，避免据此推算连续同口径增速。","t21 t22 t23 t24 t25 t26")
section(4,"按收费公路管理局同版年报，2021 至 2024 年收费公路由 2,457 公里增至 3,020 公里，日均交易量由 359 万笔增至 506 万笔。2025 年 12 月通报的在营收费公路长度约为 3,116 公里，同期非收费国道超过 4.76 万公里。",
        "年报的完工口径和 12 月运营口径略有差别。车道公里、道路里程和交易笔数不能互相替代，两类国家道路都不代表全部地方路网。","bpjt tol")
section(5,"2025 年统计局公报记录国内海运旅客 3,050 万人次、货量 5.084 亿吨。货量同比按该版为 16.56%，与上年首发数直接比较却会得到约 34.1%。两版基数差异大，判断增速时应采用同版同比。",
        "这里保留各年首发公报的原有精度，未查明差异究竟来自覆盖范围还是修订。河湖及渡运与国内海运分列。","t23 t24 t25 t26")
section(6,"2025 年境内航班发送 5,980 万人次，国际航班发送 2,050 万人次。同版公报显示国内客运同比下降 5.82%，国际客运增长 8.14%。到 2026 年前七个月，国际航班客流也出现 0.74% 的同比下降。",
        "按航空旅客出发人次统计，不能用国际航班人次推算入境游客数。2021 年国际客流原表为 62.79 万人次。","t21 t24 t25 t26")
section(7,"2021 至 2025 年，全国用电量由 31.41 万吉瓦时升至 45.50 万吉瓦时。仅 2025 年，PLN 体系以外的工业用电量就增加 33,901 吉瓦时，约占全国用电增量的四分之三。一次能源供应中煤炭占 41.04%，新能源与可再生能源合占 15.71%。",
        "PLN 之外的工业用电包含多种供电方式。一次能源构成和电力供应构成的分母不同，能源手册的一次能源比例还剔除了传统生物质。","heesi")
section(8,"2025 年制造业增加值增长 5.30%，高于 2024 年的 4.43%，占 GDP 比重达到 19.07%。同期钢铁及冶金部门购煤量由约 6,952 万吨升至 7,630 万吨。2026 年第三季度央行制造业指数为 52.28，继续位于扩张区间。",
        "行业购煤按销售去向分类，受库存和工艺变化影响。调查指数与增加值的同比增速不能直接比较。","man22 man25 heesi pmi")
section(9,"2025 年收获面积同比增长 12.69%，可碾磨干稻谷产量增长 13.29%。用公布的面积和产量复算，平均每公顷产量从约 5.29 吨增至 5.32 吨，面积扩大对增产的贡献更突出。同年折合居民食用大米 3,469 万吨。",
        "收获面积可包含同一耕地多季收获。干稻谷、收获时稻谷和折算大米是生产链上不同阶段的量，不作合计。","p22 p23 p25")
section(10,"2025 年商品出口额增长至 2,829.09 亿美元，进口额为 2,418.57 亿美元，顺差约 410.52 亿美元。煤炭出口量却从 5.553 亿吨回落至 5.226 亿吨，单一大宗商品的实物量无法代表全部出口金额走势。",
        "海运统计包含大量国内运输。商品贸易使用美元当年金额，国民账户另列按 2010 年不变价计算的货物与服务进出口。","heesi")
section(11,"2025 年实际 GDP 增长约 5.11%，2026 年第三季度同比增长 5.47%。经审计的 2025 年国家预算收入为 2,765.13 万亿印尼盾，支出 3,435.46 万亿印尼盾，财政部公布赤字占 GDP 的 2.81%。",
        "支出包含对地方转移支付。财政部以万亿印尼盾保留两位小数，直接相减与公布赤字相差 0.01 万亿，保留其列报值。","heesi gdp budget lkpp")
section(12,"2021 至 2024 年，全国住户调查中的居民上网比例从 62.10% 升至 72.78%。央行标准二维码 QRIS 的接入商户到 2025 年末达到 4,275 万家，比 2024 年末多约 685 万家。",
        "QRIS 统计中包括捐赠和公共服务类别。接入商户数不直接反映使用频率，也无法换算成上网人数。居民上网率暂止于 2024 年。","net22 net24 bi21 bi22 bi23 bi24 bi25")
section(13,"财政部功能分类决算显示，中央政府国防支出从 2021 年的约 125.8 万亿印尼盾升至 2024 年的约 190.3 万亿，占中央政府支出的比重从约 6.3% 升至 7.6%。",
        "按全国年度财政功能分类，分母不含地方转移。2025 年的 245.2 万亿为预算展望，未用该数与审计后的总支出计算比重。","budget lkpp")
section(14,"中苏拉威西重建项目截至 2024 年末交付 3,880 套达到项目韧性标准的住房。受益资格重核后，住房目标从 7,000 套调为 3,600 套。实绩相当于修订目标的 107.8%，相当于最初目标的 55.4%。",
        "项目数据不代表所有灾民住房需求。社会保护与卫生功能支出覆盖日常服务，不能全部归为灾害应对经费。","csr budget")
section(15,"2025 年国际收支经常账户逆差由上年的 85.83 亿美元缩窄至 14.54 亿美元。对外合作方面，财政部报告国际发展合作基金拨付赠款 5,332.3 亿印尼盾，达到机构当年 4,220 亿目标的 126.36%。",
        "基金包含计划表之外的人道援助。该机构对外拨付、国家预算接受赠款和国际收支差额的方向及统计范围不同。","aid heesi lkpp")
case("亚齐海啸后的社区重建","2004–2012",
     "世界银行对社区安置恢复与重建项目的总结记录，项目在 176 个村开展工作，协助重建或修复约 1.5 万套住宅，并恢复基本社区设施。项目后期住房入住率达 97.3%。",
     "入住率与建筑质量需分开评价。项目检查发现部分房屋抗震性能不足，随后组织了加固，不能把入住率当成抗震合格率。","aceh")
case("中苏拉威西永久住房交付与搬迁","2018–2024",
     "地震和海啸后，世界银行支持的中苏拉威西修复与重建项目至 2024 年底交付 3,880 套住房。项目评估另计有 11,358 名受灾者搬进建成的新居，住房交付和居民迁入分别跟踪。",
     "套数与人数使用不同指标。不能通过直接相除估计整个受灾地区的家庭规模，也不能由项目完成率推断全省恢复程度。","csr")
case("岛屿名录中的新增和净变动","2023–2025",
     "地理空间信息局在 2024 年通报中指出，核查过程登记了 63 个新增岛屿，但与上年相比名录总数只增加 6 个。2025 年卷继续收录 17,380 个标准岛名。",
     "实地核验、侵蚀、沉积和陆地合并均可能影响名录。不能将新增与净增之间的差额全部解释成岛屿沉没。","big24 big25")

profile = dict(id="IDN",title="印度尼西亚",local="Republik Indonesia",
    lead="印尼 2025 年版名录收录 17,380 个标准岛名。同年国内海运客流增长，国内航班客流却下降。全国电力消费的增量中，约四分之三来自国家电力公司体系外的工业用电。",
    sources=sources,sections=sections,series=sorted(series,key=lambda s:s["domain"]),cases=cases)


def render():
    return (json.dumps(profile,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode("utf-8")


if __name__ == "__main__":
    (BASE/"profile.json").write_bytes(render())
