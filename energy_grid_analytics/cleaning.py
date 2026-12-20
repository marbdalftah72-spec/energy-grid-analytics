"""Cleaning: dedupe, sort, gap fill, outlier clipping, resampling."""
from __future__ import annotations
from datetime import timedelta
from .models import MeterReading, ReadingQuality
from .utils import mean, stdev, percentile, hour_bucket

def sort_readings(readings): return sorted(readings,key=lambda r:(r.meter_id,r.timestamp))
def dedupe(readings, keep="last"):
    seen={}
    for r in sort_readings(readings):
        key=(r.meter_id,r.timestamp)
        if key not in seen or keep=="last": seen[key]=r
    return sort_readings(seen.values())
def drop_bad(readings): return [r for r in readings if r.is_valid_quality]
def clip_outliers(readings, field="power_kw", lo_pct=1, hi_pct=99):
    if len(readings)<4: return list(readings)
    vals=[getattr(r,field) for r in readings]; lo,hi=percentile(vals,lo_pct),percentile(vals,hi_pct)
    out=[]
    for r in readings:
        v=getattr(r,field)
        if v<lo or v>hi:
            import copy; r2=copy.deepcopy(r); setattr(r2,field,max(lo,min(hi,v))); r2.quality=ReadingQuality.ESTIMATED; out.append(r2)
        else: out.append(r)
    return out
def detect_gaps(readings, expected_minutes=60):
    gaps=[]; by={}
    for r in sort_readings(readings): by.setdefault(r.meter_id,[]).append(r)
    for meter,rows in by.items():
        for a,b in zip(rows,rows[1:]):
            mins=(b.timestamp-a.timestamp).total_seconds()/60
            if mins>expected_minutes*1.5:
                gaps.append({"meter_id":meter,"from":a.timestamp.isoformat(),"to":b.timestamp.isoformat(),
                             "missing_intervals":int(mins//expected_minutes)-1})
    return gaps
def fill_gaps(readings, expected_minutes=60):
    """Linear interpolation for missing intervals, marked ESTIMATED."""
    by={}
    for r in sort_readings(readings): by.setdefault(r.meter_id,[]).append(r)
    out=[]
    for meter,rows in by.items():
        for i,row in enumerate(rows):
            out.append(row)
            if i+1<len(rows):
                nxt=rows[i+1]; step=timedelta(minutes=expected_minutes); t=row.timestamp+step; total=(nxt.timestamp-row.timestamp).total_seconds()
                while t<nxt.timestamp:
                    frac=(t-row.timestamp).total_seconds()/total if total else 0
                    out.append(MeterReading(meter_id=meter,timestamp=t,
                        energy_kwh=row.energy_kwh+(nxt.energy_kwh-row.energy_kwh)*frac,
                        power_kw=row.power_kw+(nxt.power_kw-row.power_kw)*frac,
                        voltage_v=row.voltage_v,current_a=row.current_a,power_factor=row.power_factor,
                        frequency_hz=row.frequency_hz,quality=ReadingQuality.ESTIMATED,node_id=row.node_id))
                    t+=step
    return sort_readings(out)
def resample_hourly(readings):
    buckets={}
    for r in readings:
        key=(r.meter_id,hour_bucket(r.timestamp)); buckets.setdefault(key,[]).append(r)
    out=[]
    for (meter,ts),rows in sorted(buckets.items()):
        out.append(MeterReading(meter_id=meter,timestamp=ts,energy_kwh=sum(x.energy_kwh for x in rows),
            power_kw=mean([x.power_kw for x in rows]),voltage_v=mean([x.voltage_v for x in rows]),
            current_a=mean([x.current_a for x in rows]),power_factor=mean([x.power_factor for x in rows]),
            frequency_hz=mean([x.frequency_hz for x in rows]),node_id=rows[0].node_id))
    return out
def rolling_mean(values,window=3):
    if window<=0: raise ValueError("window must be > 0")
    return [mean(values[max(0,i-window+1):i+1]) for i in range(len(values))]
