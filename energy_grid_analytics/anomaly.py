"""Anomaly and power-quality detection."""
from __future__ import annotations
import uuid
from .models import Alert, Severity
from .utils import mean, stdev, median, percentile
from .config import GridConfig

def _alert(node,sev,code,msg,r=None,value=None,threshold=None):
    return Alert(alert_id=uuid.uuid4().hex[:12],node_id=node,severity=sev,code=code,message=msg,
                 timestamp=r.timestamp if r else __import__("datetime").datetime.now(__import__("datetime").timezone.utc),
                 value=value,threshold=threshold)
def zscore_anomalies(readings,field="power_kw",threshold=3.0):
    vals=[getattr(r,field) for r in readings]; mu,sd=mean(vals),stdev(vals)
    if sd==0: return []
    out=[]
    for r in readings:
        z=(getattr(r,field)-mu)/sd
        if abs(z)>=threshold:
            out.append({"meter_id":r.meter_id,"timestamp":r.timestamp.isoformat(),"field":field,
                        "value":getattr(r,field),"z_score":round(z,4),"mean":round(mu,4),"stdev":round(sd,4)})
    return out
def iqr_outliers(readings,field="power_kw",k=1.5):
    vals=[getattr(r,field) for r in readings]
    if len(vals)<4: return []
    q1,q3=percentile(vals,25),percentile(vals,75); iqr=q3-q1; lo,hi=q1-k*iqr,q3+k*iqr
    return [{"meter_id":r.meter_id,"timestamp":r.timestamp.isoformat(),"value":getattr(r,field),
             "lower":round(lo,4),"upper":round(hi,4)} for r in readings if getattr(r,field)<lo or getattr(r,field)>hi]
def sudden_changes(readings,pct_threshold=80.0):
    out=[]; by={}
    for r in sorted(readings,key=lambda x:(x.meter_id,x.timestamp)): by.setdefault(r.meter_id,[]).append(r)
    for meter,rows in by.items():
        for a,b in zip(rows,rows[1:]):
            if a.power_kw:
                pct=(b.power_kw-a.power_kw)/abs(a.power_kw)*100
                if abs(pct)>=pct_threshold:
                    out.append({"meter_id":meter,"timestamp":b.timestamp.isoformat(),"from_kw":a.power_kw,
                                "to_kw":b.power_kw,"change_pct":round(pct,2)})
    return out
def power_quality_alerts(readings,config=None):
    cfg=config or GridConfig(); alerts=[]
    lo_v=cfg.nominal_voltage_v*(1-cfg.voltage_tolerance_pct/100); hi_v=cfg.nominal_voltage_v*(1+cfg.voltage_tolerance_pct/100)
    for r in readings:
        if r.voltage_v and not (lo_v<=r.voltage_v<=hi_v):
            sev=Severity.CRITICAL if r.voltage_v<lo_v*0.9 or r.voltage_v>hi_v*1.1 else Severity.WARNING
            alerts.append(_alert(r.node_id,sev,"VOLTAGE_OUT_OF_BAND",f"Voltage {r.voltage_v}V outside [{lo_v:.1f},{hi_v:.1f}]",r,r.voltage_v,hi_v))
        if abs(r.frequency_hz-cfg.nominal_frequency_hz)>cfg.frequency_tolerance_hz:
            alerts.append(_alert(r.node_id,Severity.WARNING,"FREQUENCY_DEVIATION",f"Frequency {r.frequency_hz}Hz deviates from {cfg.nominal_frequency_hz}Hz",r,r.frequency_hz,cfg.nominal_frequency_hz))
        if 0<abs(r.power_factor)<cfg.min_power_factor:
            alerts.append(_alert(r.node_id,Severity.WARNING,"LOW_POWER_FACTOR",f"Power factor {r.power_factor} below {cfg.min_power_factor}",r,r.power_factor,cfg.min_power_factor))
        if r.power_kw<0:
            alerts.append(_alert(r.node_id,Severity.INFO,"REVERSE_POWER",f"Reverse power flow {r.power_kw} kW (export)",r,r.power_kw,0))
    return alerts
def flatline_detection(readings,min_run=6):
    out=[]; by={}
    for r in sorted(readings,key=lambda x:(x.meter_id,x.timestamp)): by.setdefault(r.meter_id,[]).append(r)
    for meter,rows in by.items():
        run=1
        for a,b in zip(rows,rows[1:]):
            run=run+1 if b.power_kw==a.power_kw else 1
            if run==min_run:
                out.append({"meter_id":meter,"timestamp":b.timestamp.isoformat(),"value_kw":b.power_kw,"run_length":run})
    return out
def zero_consumption(readings):
    return [{"meter_id":r.meter_id,"timestamp":r.timestamp.isoformat()} for r in readings if r.energy_kwh==0 and r.power_kw==0]
