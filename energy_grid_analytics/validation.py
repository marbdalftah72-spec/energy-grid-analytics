"""Validation rules for readings, nodes, tariffs and batches."""
from __future__ import annotations
import math
from .models import MeterReading, GridNode, TariffPlan, ReadingQuality

class ValidationError(ValueError):
    def __init__(self, errors):
        self.errors=list(errors); super().__init__("; ".join(self.errors))

def _finite(name,v,errors):
    if v is None or (isinstance(v,float) and (math.isnan(v) or math.isinf(v))):
        errors.append(f"{name} must be finite"); return False
    return True

def validate_reading(r: MeterReading, *, strict=False):
    e=[]
    if not r.meter_id or not str(r.meter_id).strip(): e.append("meter_id is required")
    for n in ("energy_kwh","power_kw","voltage_v","current_a","power_factor","frequency_hz"):
        _finite(n,getattr(r,n),e)
    if r.energy_kwh < 0: e.append("energy_kwh must be >= 0")
    if strict and r.energy_kwh > 100000: e.append("energy_kwh implausibly large")
    if not (-1.0 <= r.power_factor <= 1.0): e.append("power_factor must be in [-1,1]")
    if r.voltage_v < 0: e.append("voltage_v must be >= 0")
    if strict and not (0 <= r.voltage_v <= 500000): e.append("voltage_v out of range")
    if r.current_a < 0: e.append("current_a must be >= 0")
    if not (40 <= r.frequency_hz <= 70): e.append("frequency_hz must be in [40,70]")
    if r.timestamp is None: e.append("timestamp is required")
    return e

def validate_node(n: GridNode):
    e=[]
    if not n.node_id: e.append("node_id is required")
    if not n.name: e.append("name is required")
    if n.capacity_kw < 0: e.append("capacity_kw must be >= 0")
    if n.voltage_kv <= 0: e.append("voltage_kv must be > 0")
    if not (-90 <= n.latitude <= 90): e.append("latitude out of range")
    if not (-180 <= n.longitude <= 180): e.append("longitude out of range")
    if n.parent_id and n.parent_id==n.node_id: e.append("node cannot be its own parent")
    return e

def validate_tariff(t: TariffPlan):
    e=[]
    if not t.plan_id: e.append("plan_id is required")
    if t.base_rate_per_kwh < 0: e.append("base_rate_per_kwh must be >= 0")
    if t.fixed_charge < 0: e.append("fixed_charge must be >= 0")
    if not (0 <= t.tax_rate <= 1): e.append("tax_rate must be in [0,1]")
    for h in t.peak_hours:
        if not (0 <= int(h) <= 23): e.append(f"peak hour {h} out of range")
    prev=0
    for limit,rate in t.tiers:
        if rate < 0: e.append("tier rate must be >= 0")
        if limit is not None:
            if limit <= prev: e.append("tier limits must increase")
            prev=limit
    return e

def validate_batch(readings, *, strict=False):
    """Return (valid, invalid) where invalid is [(reading, errors)]."""
    valid=[]; invalid=[]
    seen=set()
    for r in readings:
        errs=validate_reading(r, strict=strict)
        key=(r.meter_id, r.timestamp.isoformat())
        if key in seen: errs.append("duplicate reading for meter/timestamp")
        seen.add(key)
        (invalid if errs else valid).append((r,errs) if errs else r)
    return valid, invalid

def assert_valid_reading(r, **kw):
    errs=validate_reading(r,**kw)
    if errs: raise ValidationError(errs)
    return r

def assert_valid_node(n):
    errs=validate_node(n)
    if errs: raise ValidationError(errs)
    return n

def assert_valid_tariff(t):
    errs=validate_tariff(t)
    if errs: raise ValidationError(errs)
    return t

def quality_score(readings):
    if not readings: return 0.0
    good=sum(1 for r in readings if r.quality==ReadingQuality.GOOD)
    est=sum(1 for r in readings if r.quality==ReadingQuality.ESTIMATED)
    return round((good+0.5*est)/len(readings),6)
