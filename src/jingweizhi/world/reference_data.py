"""Display-only translations of frequent Japanese customs labels and civilian airport names."""
from src.jingweizhi.geography.regions import *
def links():
 rail=[{**r,**{k:int(r[k]) for k in ('year','station_records','parts')}} for r in csv.DictReader((OUT/'jp_rail_operators.csv').open(encoding='utf-8-sig'))]
 trade=dict(x.split('=') for x in """304=美国 103=韩国 601=澳大利亚 111=泰国 110=越南 147=阿联酋 213=德国 113=马来西亚 137=沙特阿拉伯 118=印度尼西亚 112=新加坡 123=印度 302=加拿大 205=英国 117=菲律宾 305=墨西哥 210=法国 220=意大利 207=荷兰 215=瑞士 410=巴西 409=智利 208=比利时 551=南非 206=爱尔兰 140=卡塔尔 138=科威特 224=俄罗斯 218=西班牙 312=巴拿马 223=波兰 606=新西兰 203=瑞典 234=土耳其 407=秘鲁 245=捷克 141=阿曼 127=孟加拉国 225=奥地利 602=巴布亚新几内亚 120=柬埔寨 143=以色列""".split())
 air=dict(x.split('=') for x in """東京国際=东京羽田 成田国際=成田 関西国際=关西 大阪国際=大阪伊丹 中部国際=中部国际 新千歳=新千岁 那覇=那霸 神戸=神户 広島=广岛 福岡=福冈 宮崎=宫崎 鹿児島=鹿儿岛 北九州=北九州 仙台=仙台 松山=松山 長崎=长崎 新潟=新潟 青森=青森 静岡=静冈 岡山=冈山""".split())
 (OUT/'flow-data.js').write_text('const FLOW='+dump(dict(rail=rail,trade=trade,air=air))+';',encoding='utf8')
if __name__=='__main__':links()
