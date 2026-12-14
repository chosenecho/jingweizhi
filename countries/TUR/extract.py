"""Annual public accounts. National rows use millions of current Turkish lira."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,row,check,euro,oecd

ISO,GEO="TUR","TR"


def national(folder):
    import fitz
    with fitz.open(folder/"budget2027",filetype="pdf") as doc:
        sections={i:[v.strip() for v in doc[i-1].get_text().splitlines()] for i in (15,20)}
    fiscal,functions=sections[15],sections[20]
    check(fiscal[22:27]==list(YEARS[:5]),"Table 3 years")
    check(functions[17:22]==list(YEARS[:5]),"Table 8 years")
    def nums(page,name,base):
        z=sections[page]
        i=z.index(name)+1
        cells=" ".join(z[i:i+26]).split()
        a=[int(cells[int(y)-base].replace(".","")) for y in YEARS[:5]]
        return dict(zip(YEARS,a))

    for page,heading,d,label in [
        (15,"MERKEZİ YÖNETİM BÜTÇE GİDERLERİ",11,"预算总支出"),
        (15,"MERKEZİ YÖNETİM BÜTÇE GELİRLERİ",11,"预算总收入"),
        (15,"BÜTÇE DENGESİ",11,"预算余额"),
        (15,"FAİZ DIŞI BÜTÇE DENGESİ",11,"初级预算余额"),
        (15,"FAİZ HARİÇ BÜTÇE GİDERLERİ",11,"不含利息预算支出"),
        (15,"VIII. FAİZ GİDERLERİ",11,"利息支出"),
        (15,"I.Genel Bütçe Vergi Gelirleri",11,"一般预算税收"),
        (15,"IV. SERMAYE GİDERLERİ",11,"资本支出"),
        (15,"III. CARİ TRANSFERLER",11,"经常转移支出"),
        (15,"-Tarımsal Destekleme Ödemeleri",9,"农业支持支付"),
        (20,"SAVUNMA HİZMETLERİ",13,"国防功能支出"),
        (20,"EKONOMİK İŞLER VE HİZMETLER",11,"经济事务与服务支出"),
        (20,"ÇEVRE KORUMA HİZMETLERİ",1,"环境保护支出"),
        (20,"İSKAN VE TOPLUM REFAHI HİZMETLERİ",14,"住房与社区福利支出"),
        (20,"SAĞLIK HİZMETLERİ",11,"医疗卫生支出"),
        (20,"EĞİTİM HİZMETLERİ",11,"教育支出"),
        (20,"SOSYAL GÜVENLİK VE SOSYAL YARDIM HİZMETLERİ",14,"社会保障及社会援助支出")]:
        base,table=(2002,3) if page==15 else (2006,8)
        yield row(d,"中央政府"+label,"百万土耳其里拉","budget2027",
                  f"PDF p.{page} · Tablo {table} · {heading}",nums(page,heading,base),
                  "2027年预算说明中的2021至2025年历史执行数，采用当年价格。与一般政府账户范围不同。名义变动未扣除通胀。")
    for y,a in nums(15,"MERKEZİ YÖNETİM BÜTÇE GİDERLERİ",2002).items():
        check(abs(a-nums(20,"TOPLAM",2006)[y])<=1,y)

def extract(folder):
    hashes={s["id"]:hashlib.sha256((folder/s["id"]).read_bytes()).hexdigest() for s in SOURCES if s["extract"]}
    return dict(hashes=hashes,series=[*euro(folder,GEO),*oecd(folder,ISO),*national(folder)])


def fetch(folder):
    import requests
    folder.mkdir(parents=True,exist_ok=True)
    for s in SOURCES:
        f=folder/s["id"]
        if s["extract"] and not f.exists():
            if s["id"]!="budget2027":
                r=requests.get(s["url"],timeout=80)
                r.raise_for_status()
                f.write_bytes(r.content)
            else:
                data=bytearray()
                tag=None
                size=1
                while len(data)<size:
                    start=len(data)
                    r=requests.get(s["url"],headers={"Range":f"bytes={start}-{start+799999}"},timeout=80)
                    r.raise_for_status()
                    if r.status_code==200:
                        data=bytearray(r.content)
                        break
                    check(r.status_code==206 and len(r.content)>0,"range response")
                    size=int(r.headers["Content-Range"].split("/")[-1])
                    if start==0:
                        tag=r.headers.get("ETag")
                    check(r.headers.get("ETag")==tag and r.headers["Content-Range"]==
                          f"bytes {start}-{start+len(r.content)-1}/{size}","inconsistent byte ranges")
                    data.extend(r.content)
                f.write_bytes(data)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--fetch",action="store_true",
                    help="retrieve outstanding input files to cache/candidate without overwriting the release")
    args=ap.parse_args()
    directory=CACHE
    if args.fetch:
        directory=CACHE/"candidate"
        fetch(directory)
    obj=extract(directory)
    out=directory/"facts.json"
    out.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(ISO,len(obj["hashes"]),"files",len(obj["series"]),"series",out)
    if (ROOT/"facts.json").exists():
        prior=json.loads((ROOT/"facts.json").read_text(encoding="utf-8"))
        for k in obj:
            print(k,"unchanged" if prior[k]==obj[k] else "review differences before release")

