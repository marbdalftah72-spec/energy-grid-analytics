"""Deterministic synthetic grid data for demos and tests."""
from __future__ import annotations
import math, random
from datetime import datetime,timedelta,timezone
from .models import MeterReading, GridNode, NodeType

def daily_shape(hour):
    """Typical load shape: morning + evening peaks, overnight trough (0..1)."""
    return 0.35+0.25*math.exp(-((hour-8)**2)/8)+0.40*math.exp(-((hour-19)**2)/6)
def generate_readings(meters=5,days=7,start=None,seed=42,base_kw=10.0):
    rng=random.Random(seed); start=start or datetime(2026,1,1,tzinfo=timezone.utc)
    out=[]
    for m in range(meters):
        meter_id=f"METER-{m+1:03d}"; scale=base_kw*(0.6+rng.random())
        for h in range(days*24):
            ts=start+timedelta(hours=h)
            weekend=0.8 if ts.weekday()>=5 else 1.0
            kw=max(0.05,scale*daily_shape(ts.hour)*weekend*(0.9+rng.random()*0.2))
            out.append(MeterReading(meter_id=meter_id,timestamp=ts,energy_kwh=round(kw,6),power_kw=round(kw,6),
                voltage_v=round(230+rng.uniform(-4,4),2),current_a=round(kw*1000/230,3),
                power_factor=round(rng.uniform(0.9,0.99),3),frequency_hz=round(50+rng.uniform(-0.08,0.08),3),
                node_id=f"NODE-{m+1:03d}"))
    return sorted(out,key=lambda r:(r.timestamp,r.meter_id))
def generate_network(substations=2,feeders_per=3,meters_per_feeder=10):
    nodes=[]
    for s in range(substations):
        sid=f"SUB-{s+1}"; nodes.append(GridNode(sid,f"Substation {s+1}",NodeType.SUBSTATION,"",5000,33,"north" if s%2==0 else "south"))
        for f in range(feeders_per):
            fid=f"{sid}-F{f+1}"; nodes.append(GridNode(fid,f"Feeder {s+1}-{f+1}",NodeType.FEEDER,sid,1500,11))
            for m in range(meters_per_feeder):
                mid=f"{fid}-M{m+1}"; nodes.append(GridNode(mid,f"Meter {s+1}-{f+1}-{m+1}",NodeType.METER,fid,50,0.4))
    return nodes
def solar_profile(hours=24,peak_kw=5.0):
    return [round(max(0.0,peak_kw*math.sin(math.pi*(h-6)/12)) if 6<=h<=18 else 0.0,6) for h in range(hours)]
def battery_dispatch(load_kw,solar_kw,capacity_kwh=10.0,max_rate_kw=5.0,initial_soc=0.5):
    soc=capacity_kwh*initial_soc; out=[]
    for load,solar in zip(load_kw,solar_kw):
        net=load-solar
        if net>0: discharge=min(net,max_rate_kw,soc); soc-=discharge; grid=net-discharge; charge=0.0
        else: charge=min(-net,max_rate_kw,capacity_kwh-soc); soc+=charge; grid=0.0; discharge=0.0
        out.append({"load_kw":load,"solar_kw":solar,"charge_kw":round(charge,6),
                    "discharge_kw":round(discharge,6),"grid_kw":round(grid,6),"soc_kwh":round(soc,6)})
    return out
