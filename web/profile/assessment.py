"""Build reproducible, source-bound profile evidence from the published tables."""
import hashlib
import json
import math
import re
from pathlib import Path
from statistics import median

RULE = "B.1"
TECH = ("GB.XPD.RSDV.GD.ZS", "SP.POP.SCIE.RD.P6")
INDUSTRY = ("NV.IND.MANF.CD", "NV.IND.MANF.ZS")
# Recheck wording, sample and source revisions before adding any approval.
REVIEW = {
    "2021": ("c686fd6fe07b9511c2397229cba8ad48388cf1aa81ae8bfdbfc766f9420f3470", "KOR JPN USA DEU", "MEX ARG ZAF CHL ROU"),
    "2022": ("5077c0691ea581021deb6bf4410bea94e399a57723699a9214346d1f823841f5", "KOR JPN USA DEU", "MEX ARG ZAF CHL ROU"),
    "2023": ("7c28a5d4a83111ad42fcfe7b2c767f9f7be91bb8c1b31e99503ad4701969563e", "KOR JPN DEU", "MEX ARG ROU"),
}
APPROVED = {(code, year): (direction, revision)
            for year, (revision, high, low) in REVIEW.items()
            for direction, codes in (("high", high), ("low", low))
            for code in codes.split()}
FLAGS = "ABWAW AFGAF AGOAO AIAAI ALAAX ALBAL ANDAD AREAE ARGAR ARMAM ASMAS ATAAQ ATFTF ATGAG AUSAU AUTAT AZEAZ BDIBI BELBE BENBJ BESBQ BFABF BGDBD BGRBG BHRBH BHSBS BIHBA BLMBL BLRBY BLZBZ BMUBM BOLBO BRABR BRBBB BRNBN BTNBT BVTBV BWABW CAFCF CANCA CCKCC CHECH CHLCL CHNCN CIVCI CMRCM CODCD COGCG COKCK COLCO COMKM CPVCV CRICR CUBCU CUWCW CXRCX CYMKY CYPCY CZECZ DEUDE DJIDJ DMADM DNKDK DOMDO DZADZ ECUEC EGYEG ERIER ESHEH ESPES ESTEE ETHET FINFI FJIFJ FLKFK FRAFR FROFO FSMFM GABGA GBRGB GEOGE GGYGG GHAGH GIBGI GINGN GLPGP GMBGM GNBGW GNQGQ GRCGR GRDGD GRLGL GTMGT GUFGF GUMGU GUYGY HKGHK HMDHM HNDHN HRVHR HTIHT HUNHU IDNID IMNIM INDIN IOTIO IRLIE IRNIR IRQIQ ISLIS ISRIL ITAIT JAMJM JEYJE JORJO JPNJP KAZKZ KENKE KGZKG KHMKH KIRKI KNAKN KORKR KWTKW LAOLA LBNLB LBRLR LBYLY LCALC LIELI LKALK LSOLS LTULT LUXLU LVALV MACMO MAFMF MARMA MCOMC MDAMD MDGMG MDVMV MEXMX MHLMH MKDMK MLIML MLTMT MMRMM MNEME MNGMN MNPMP MOZMZ MRTMR MSRMS MTQMQ MUSMU MWIMW MYSMY MYTYT NAMNA NCLNC NERNE NFKNF NGANG NICNI NIUNU NLDNL NORNO NPLNP NRUNR NZLNZ OMNOM PAKPK PANPA PCNPN PERPE PHLPH PLWPW PNGPG POLPL PRIPR PRKKP PRTPT PRYPY PSEPS PYFPF QATQA REURE ROURO RUSRU RWARW SAUSA SDNSD SENSN SGPSG SGSGS SHNSH SJMSJ SLBSB SLESL SLVSV SMRSM SOMSO SPMPM SRBRS SSDSS STPST SURSR SVKSK SVNSI SWESE SWZSZ SXMSX SYCSC SYRSY TCATC TCDTD TGOTG THATH TJKTJ TKLTK TKMTM TLSTL TONTO TTOTT TUNTN TURTR TUVTV TWNTW TZATZ UGAUG UKRUA UMIUM URYUY USAUS UZBUZ VATVA VCTVC VENVE VGBVG VIRVI VNMVN VUTVU WLFWF WSMWS YEMYE ZAFZA ZMBZM ZWEZW XKXXK"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def read(root, name):
    text = (root / name).read_text(encoding="utf-8-sig")
    return json.loads(text.partition("=")[2].strip().rstrip(";"))


def evidence(world, data):
    samples, records = {}, {}
    meta = world["metrics"]
    countries = set(data["countries"]) & set(world["ent"])
    keys = TECH + INDUSTRY
    sources = {k: digest(meta[k]) for k in keys if k in meta}

    def point(code, key, year):
        metric = data["metrics"].get(key, {})
        if key not in sources or metric.get("excluded", {}).get(code, {}).get(year):
            return None
        flag = world["flags"].get(code, {}).get(key, {}).get(year, "")
        # Restrict judgments to the original single-source series. Even an
        # official supplement can have a different definition or vintage.
        if re.search("补录|估算|模型|预测|断点|口径|修订|break|estimate|model|forecast|provisional|revision|change", flag, re.I):
            return None
        value = world["obs"].get(code, {}).get(key, {}).get(year)
        if isinstance(value, (float, int)) and math.isfinite(value) and value >= 0:
            return [value, flag]

    years = sorted({str(y) for k in keys for y in data["metrics"].get(k, {}).get("years", [])})
    for year in years:
        rows = {}
        for code in sorted(countries):
            pair = [point(code, k, year) for k in TECH]
            if all(pair):
                rows[code] = pair
        if len(rows) >= 20:
            medians = [median(row[i][0] for row in rows.values()) for i in range(2)]
            revision = digest([RULE, year, [sources[k] for k in TECH], rows])
            samples[year] = dict(medians=medians, revision=revision,
                                 rows={k: [v[0] for v in row] for k, row in rows.items()})
            for code, row in rows.items():
                diff = [cell[0] - mid for cell, mid in zip(row, medians)]
                direction = "high" if min(diff) > 0 else "low" if max(diff) < 0 else "mixed"
                approved = APPROVED.get((code, year)) == (direction, revision)
                records.setdefault(code, {}).setdefault(year, {})["tech"] = dict(
                    direction=direction, reviewed=approved and direction != "mixed")

    for code in sorted(world["ent"]):
        history = []
        for year in years:
            scale, share = (point(code, key, year) for key in INDUSTRY)
            if not share or share[0] > 100 or (history and (
                    int(year) != int(history[-1][0]) + 1 or history[-1][2] != share[1])):
                history = []
            if not share or share[0] > 100:
                continue
            history.append([year, *share])
            if scale or len(history) >= 3:
                record = records.setdefault(code, {}).setdefault(year, {})
                if scale:
                    record["structure"] = [scale[0], share[0]]
                if len(history) >= 3:
                    record["trend"] = [v[:2] for v in history]
                record["revision"] = digest([RULE, code, sources, history, scale])
    return dict(rule=RULE, records=records, samples=samples, sources=sources)


def build(target):
    root = Path(target)
    world = read(root, "nations.js")
    data = read(root, "strength-index.js")["data"]
    report = evidence(world, data)
    report["flags"] = {s[:3]: "".join(chr(127397 + ord(c)) for c in s[3:])
                       for s in FLAGS.split() if s[:3] in world["ent"]}
    js = json.dumps(report, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    (root / "profile-findings.js").write_bytes(("const PROFILE_FINDINGS=" + js + ";\n").encode())
