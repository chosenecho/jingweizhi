"""Offline import of reviewed WPI point evidence for existing directory records."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

from .common.paths import ROOT

EVIDENCE = ROOT / 'research/expansion'
CURATED = ROOT / 'data/curated'
URL = 'https://services2.arcgis.com/jUpNdisbWqRpMo35/arcgis/rest/services/WPI_Ports2017/FeatureServer/0/query'
LICENSE_HASH = '984c3e67aa244dc13da36c4c33788e64dce7489de0ff2177706107e2f2d07fa9'

# Reviewed source spellings, frozen independently of future directory changes.
HOSTS = {
    "Albania": "ALB",
    "Algeria": "DZA",
    "American Samoa": "ASM",
    "Angola": "AGO",
    "Antarctica": "ATA",
    "Antigua and Barbuda": "ATG",
    "Argentina": "ARG",
    "Aruba": "ABW",
    "Australia": "AUS",
    "Bahrain": "BHR",
    "Bangladesh": "BGD",
    "Barbados": "BRB",
    "Belgium": "BEL",
    "Belize": "BLZ",
    "Benin": "BEN",
    "Bermuda": "BMU",
    "Bosnia and Herzegovina": "BIH",
    "Brazil": "BRA",
    "British Indian Ocean Territory": "IOT",
    "British Virgin Islands": "VGB",
    "Brunei": "BRN",
    "Bulgaria": "BGR",
    "Burma": "MMR",
    "Cabo Verde": "CPV",
    "Cambodia": "KHM",
    "Cameroon": "CMR",
    "Canada": "CAN",
    "Caribbean Netherlands": "BES",
    "Cayman Islands": "CYM",
    "Chile": "CHL",
    "Christmas Island": "CXR",
    "Colombia": "COL",
    "Comoros": "COM",
    "Congo (Brazzaville)": "COG",
    "Congo (Kinshasa)": "COD",
    "Cook Islands": "COK",
    "Costa Rica": "CRI",
    "Cote D'Ivoire": "CIV",
    "Croatia": "HRV",
    "Cuba": "CUB",
    "Curacao": "CUW",
    "Cyprus": "CYP",
    "Denmark": "DNK",
    "Djibouti": "DJI",
    "Dominica": "DMA",
    "Dominican Republic": "DOM",
    "Ecuador": "ECU",
    "Egypt": "EGY",
    "El Salvador": "SLV",
    "Equatorial Guinea": "GNQ",
    "Eritrea": "ERI",
    "Estonia": "EST",
    "Falkland Islands (Islas Malvinas)": "FLK",
    "Faroe Islands": "FRO",
    "Federated States of Micronesia": "FSM",
    "Fiji": "FJI",
    "Finland": "FIN",
    "France": "FRA",
    "French Guiana": "GUF",
    "French Polynesia": "PYF",
    "Gabon": "GAB",
    "Georgia": "GEO",
    "Germany": "DEU",
    "Ghana": "GHA",
    "Gibraltar": "GIB",
    "Greece": "GRC",
    "Greenland": "GRL",
    "Grenada": "GRD",
    "Guadeloupe": "GLP",
    "Guam": "GUM",
    "Guatemala": "GTM",
    "Guernsey": "GGY",
    "Guinea": "GIN",
    "Guinea-Bissau": "GNB",
    "Guyana": "GUY",
    "Haiti": "HTI",
    "Honduras": "HND",
    "Iceland": "ISL",
    "India": "IND",
    "Indonesia": "IDN",
    "Iran": "IRN",
    "Iraq": "IRQ",
    "Ireland": "IRL",
    "Isle of Man": "IMN",
    "Israel": "ISR",
    "Italy": "ITA",
    "Jamaica": "JAM",
    "Japan": "JPN",
    "Jersey": "JEY",
    "Jordan": "JOR",
    "Kenya": "KEN",
    "Kiribati": "KIR",
    "Kuwait": "KWT",
    "Latvia": "LVA",
    "Lebanon": "LBN",
    "Liberia": "LBR",
    "Libya": "LBY",
    "Lithuania": "LTU",
    "Madagascar": "MDG",
    "Malaysia": "MYS",
    "Maldives": "MDV",
    "Malta": "MLT",
    "Marshall Islands": "MHL",
    "Martinique": "MTQ",
    "Mauritania": "MRT",
    "Mauritius": "MUS",
    "Mexico": "MEX",
    "Monaco": "MCO",
    "Montenegro": "MNE",
    "Morocco": "MAR",
    "Mozambique": "MOZ",
    "Namibia": "NAM",
    "Nauru": "NRU",
    "Netherlands": "NLD",
    "New Caledonia": "NCL",
    "New Zealand": "NZL",
    "Nicaragua": "NIC",
    "Nigeria": "NGA",
    "Niue": "NIU",
    "Norfolk Island": "NFK",
    "North Korea": "PRK",
    "Northern Mariana Islands": "MNP",
    "Norway": "NOR",
    "Oman": "OMN",
    "Pakistan": "PAK",
    "Palau": "PLW",
    "Panama": "PAN",
    "Papua New Guinea": "PNG",
    "Paraguay": "PRY",
    "Peru": "PER",
    "Philippines": "PHL",
    "Poland": "POL",
    "Portugal": "PRT",
    "Puerto Rico": "PRI",
    "Qatar": "QAT",
    "Reunion": "REU",
    "Romania": "ROU",
    "Russia": "RUS",
    "Saint Helena, Ascension, and Tristan da Cunha": "SHN",
    "Saint Kitts and Nevis": "KNA",
    "Saint Lucia": "LCA",
    "Saint Pierre and Miquelon": "SPM",
    "Saint Vincent and the Grenadines (Windward Islands)": "VCT",
    "Samoa": "WSM",
    "Sao Tome and Principe": "STP",
    "Saudi Arabia": "SAU",
    "Senegal": "SEN",
    "Seychelles": "SYC",
    "Sierra Leone": "SLE",
    "Singapore": "SGP",
    "Sint Maarten": "SXM",
    "Slovenia": "SVN",
    "Solomon Islands": "SLB",
    "Somalia": "SOM",
    "South Africa": "ZAF",
    "South Georgia and South Sandwich Islands": "SGS",
    "South Korea": "KOR",
    "Spain": "ESP",
    "Sri Lanka": "LKA",
    "Sudan": "SDN",
    "Suriname": "SUR",
    "Svalbard": "SJM",
    "Sweden": "SWE",
    "Syria": "SYR",
    "Tanzania": "TZA",
    "Thailand": "THA",
    "The Bahamas": "BHS",
    "The Gambia": "GMB",
    "Timor-Leste": "TLS",
    "Togo": "TGO",
    "Tonga": "TON",
    "Trinidad and Tobago": "TTO",
    "Tunisia": "TUN",
    "Turkey": "TUR",
    "Turks and Caicos Islands": "TCA",
    "Tuvalu": "TUV",
    "U.S. Virgin Islands": "VIR",
    "Ukraine": "UKR",
    "United Arab Emirates": "ARE",
    "United Kingdom": "GBR",
    "United States": "USA",
    "Uruguay": "URY",
    "Vanuatu": "VUT",
    "Venezuela": "VEN",
    "Vietnam": "VNM",
    "Wallis and Futuna": "WLF",
    "Western Sahara": "ESH",
    "Yemen": "YEM"
}

def match(records, features):
    index = {}
    seen = set()
    for feature in features:
        a = feature['attributes']
        oid = a['OBJECTID']
        if oid in seen:
            raise ValueError(f'duplicate OBJECTID {oid}')
        seen.add(oid)
        index[f"ports:{a['World_Port_Index_Number']}-{oid}"] = feature
    points, omitted = {}, {}
    for r in records:
        if r['source'] != 'ports':
            continue
        key = r['id']
        if key in points or key in omitted:
            raise ValueError(f'duplicate directory id {key}')
        f = index.get(key)
        if not f:
            omitted[key] = 'missing'
            continue
        a = f['attributes']
        if (r['source_url'] != URL or not r['name'] or r['name'] != a['Main_Port_Name']
                or not r['host'] or r['host'] != HOSTS.get(a['Country_Code'])):
            omitted[key] = 'conflict'
            continue
        geometry = f.get('geometry') or {}
        xy = [geometry.get('x'), geometry.get('y')]
        if not all(type(n) in (float, int) and -limit <= n <= limit
                   for n, limit in zip(xy, (180, 90))) or xy == [0, 0]:
            omitted[key] = 'invalid geometry'
            continue
        points[key] = [round(n, 6) for n in xy]
    return points, omitted


def build(retrieved):
    metadata = (EVIDENCE / 'port_coordinates/item.raw').read_bytes()
    if hashlib.sha256(metadata).hexdigest() != LICENSE_HASH:
        raise ValueError('Review changed WPI license metadata before importing')
    item = json.loads(metadata)
    pages, features = [], []
    digest = hashlib.sha256()
    while True:
        offset = len(features)
        raw = (EVIDENCE / 'port_coordinates' / f'{offset}.json').read_bytes()
        page = json.loads(raw)
        if (page['geometryType'] != 'esriGeometryPoint' or page['spatialReference']['wkid'] != 4326
                or not page['features']):
            raise ValueError(f'Invalid WPI page {offset}')
        query = ('?where=1%3D1&outFields=OBJECTID%2CWorld_Port_Index_Number%2CMain_Port_Name%2CCountry_Code'
                 '&returnGeometry=true&outSR=4326&orderByFields=OBJECTID&resultRecordCount=1000'
                 f'&resultOffset={offset}&f=json')
        digest.update(raw)
        pages.append(dict(url=URL + query, sha256=hashlib.sha256(raw).hexdigest(), offset=offset))
        features.extend(page['features'])
        if not page.get('exceededTransferLimit'):
            break
    records = json.loads((CURATED / 'directory-source.json').read_bytes())['records']
    points, omitted = match(records, features)
    source = dict(url=URL, retrieved=retrieved.isoformat(), pages=pages, sha256=digest.hexdigest(),
                  version=item['name'], license='Public Domain', metadataSha256=LICENSE_HASH,
                  metadataUrl=f"https://www.arcgis.com/sharing/rest/content/items/{item['id']}?f=json",
                  note='NGA World Port Index（Esri 镜像），内容年份未核实。概略港口位置，不适用于导航。',
                  count=len(features))
    return dict(points=points, omitted=omitted, source=source)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retrieved', required=True, type=date.fromisoformat)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = build(args.retrieved)
    args.output.write_bytes(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode())
    print(len(data['points']), 'matched,', len(data['omitted']), 'omitted')
