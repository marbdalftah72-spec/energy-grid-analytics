"""Aggregation and grid KPIs."""
from __future__ import annotations
from collections import defaultdict
from .utils import mean, median, stdev, percentile, hour_bucket, day_bucket, month_key, safe_div

def total_energy(readings): return round(sum(r.energy_kwh for r in readings),6)
def peak_demand(readings):
    if not readings: return {"power_kw":0.0,"timestamp":None,"meter_id":None}
    r=max(readings,key=lambda x:x.power_kw)
    return {"power_kw":r.power_kw,"timestamp":r.timestamp.isoformat(),"meter_id":r.meter_id}
def average_power(readings): return mean([r.power_kw for r in readings])
def load_factor(readings):
    peak=peak_demand(readings)["power_kw"]; return safe_div(average_power(readings),peak)
def demand_factor(readings, connected_kw): return safe_div(peak_demand(readings)["power_kw"],connected_kw)
def diversity_factor(group_peaks, coincident_peak): return safe_div(sum(group_peaks),coincident_peak)
def summarize(readings):
    if not readings:
        return {"count":0,"total_energy_kwh":0.0,"peak_kw":0.0,"avg_kw":0.0,"load_factor":0.0,
                "avg_voltage_v":0.0,"avg_power_factor":0.0,"avg_frequency_hz":0.0,"meters":0}
    powers=[r.power_kw for r in readings]
    return {"count":len(readings),"total_energy_kwh":total_energy(readings),
      "peak_kw":max(powers),"min_kw":min(powers),"avg_kw":round(mean(powers),6),
      "median_kw":round(median(powers),6),"stdev_kw":round(stdev(powers),6),
      "p95_kw":round(percentile(powers,95),6),"load_factor":round(load_factor(readings),6),
      "avg_voltage_v":round(mean([r.voltage_v for r in readings]),4),
      "avg_power_factor":round(mean([r.power_factor for r in readings]),6),
      "avg_frequency_hz":round(mean([r.frequency_hz for r in readings]),4),
      "meters":len({r.meter_id for r in readings}),
      "start":min(r.timestamp for r in readings).isoformat(),
      "end":max(r.timestamp for r in readings).isoformat()}
def _group(readings,keyfn):
    g=defaultdict(list)
    for r in readings: g[keyfn(r)].append(r)
    return {k:summarize(v) for k,v in sorted(g.items(),key=lambda kv:str(kv[0]))}
def by_hour(readings): return _group(readings,lambda r:hour_bucket(r.timestamp).isoformat())
def by_day(readings): return _group(readings,lambda r:day_bucket(r.timestamp).date().isoformat())
def by_month(readings): return _group(readings,lambda r:month_key(r.timestamp))
def by_meter(readings): return _group(readings,lambda r:r.meter_id)
def by_node(readings): return _group(readings,lambda r:r.node_id or r.meter_id)
def hourly_profile(readings):
    g=defaultdict(list)
    for r in readings: g[r.timestamp.hour].append(r.power_kw)
    return {h:round(mean(g.get(h,[])),6) for h in range(24)}
def weekday_profile(readings):
    g=defaultdict(list)
    for r in readings: g[r.timestamp.weekday()].append(r.power_kw)
    names=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    return {names[d]:round(mean(g.get(d,[])),6) for d in range(7)}
def top_consumers(readings,n=10):
    totals=defaultdict(float)
    for r in readings: totals[r.meter_id]+=r.energy_kwh
    return sorted(({"meter_id":k,"energy_kwh":round(v,6)} for k,v in totals.items()),
                  key=lambda x:-x["energy_kwh"])[:n]
def losses(supplied_kwh, metered_kwh):
    loss=supplied_kwh-metered_kwh
    return {"supplied_kwh":supplied_kwh,"metered_kwh":metered_kwh,"loss_kwh":round(loss,6),
            "loss_pct":round(safe_div(loss,supplied_kwh)*100,4)}
def carbon_emissions(energy_kwh, factor_kg_per_kwh=0.4):
    return {"energy_kwh":energy_kwh,"factor_kg_per_kwh":factor_kg_per_kwh,
            "co2_kg":round(energy_kwh*factor_kg_per_kwh,4),"co2_tonnes":round(energy_kwh*factor_kg_per_kwh/1000,6)}
