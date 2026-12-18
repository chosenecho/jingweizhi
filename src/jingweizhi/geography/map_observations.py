"""Explicit observations derived from reviewed structured source fields."""
import math
import re

POWER_SHA256 = '4b1f93e0fd93664f18684d9b05d0a52ed9658c6a8cf0d21ff2520791379ba7fc'
POWER_URL = 'https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv'
FUELS = frozenset(('Biomass', 'Coal', 'Cogeneration', 'Gas', 'Geothermal', 'Hydro',
                   'Nuclear', 'Oil', 'Other', 'Petcoke', 'Solar', 'Storage', 'Waste',
                   'Wave and Tidal', 'Wind'))
CAPACITY = re.compile(r'([A-Za-z ]+) · 原库容量 ([0-9]+(?:\.[0-9]+)?) MW · 历史记录')


def observations_for(obj, source):
    """Return reviewed historical MW capacity observations, or an empty list.

    Accept a map object with source_id/arrangement in properties or an original
    directory record. The source is the corresponding official metadata dict.
    Its date is stored as source_date while the unknown observation date is null.
    """
    props = obj.get('properties') or {}
    source_id = props.get('source_id', obj.get('source'))
    if (source_id != 'power' or obj.get('category') != '能源设施'
            or source.get('sha256') != POWER_SHA256
            or source.get('url') != POWER_URL
            or source.get('license') != 'CC BY 4.0，https://github.com/wri/global-power-plant-database'
            or not source.get('date')):
        return []
    match = CAPACITY.fullmatch(props.get('arrangement', obj.get('arrangement', '')) or '')
    if not match or match[1] not in FUELS:
        return []
    value = float(match[2])
    if not math.isfinite(value) or value < 0:
        return []
    return [dict(key='power_capacity', unit='MW', value=value, date=None, source_date=source['date'],
                 source=dict(id='power', title=source.get('title'), url=source['url'],
                             sha256=source['sha256']),
                 notes='原库历史容量，不表示当前装机或运行。容量观测年份未知，source_date 仅为来源版本日期说明。')]


def attach_observations(obj, source):
    """Return a shallow object copy with its explicit observations array."""
    return dict(obj, observations=observations_for(obj, source))
