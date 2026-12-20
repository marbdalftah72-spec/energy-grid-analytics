"""Core domain models."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Any

class NodeType(str, Enum):
    SUBSTATION="substation"; FEEDER="feeder"; TRANSFORMER="transformer"
    METER="meter"; GENERATOR="generator"; STORAGE="storage"; LOAD="load"
class Severity(str, Enum):
    INFO="info"; WARNING="warning"; CRITICAL="critical"
class ReadingQuality(str, Enum):
    GOOD="good"; ESTIMATED="estimated"; SUSPECT="suspect"; BAD="bad"; MISSING="missing"

def _parse_ts(v):
    if isinstance(v, datetime): return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    s=str(v).replace("Z","+00:00"); dt=datetime.fromisoformat(s)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

@dataclass
class MeterReading:
    meter_id: str
    timestamp: datetime
    energy_kwh: float
    power_kw: float = 0.0
    voltage_v: float = 230.0
    current_a: float = 0.0
    power_factor: float = 0.95
    frequency_hz: float = 50.0
    quality: ReadingQuality = ReadingQuality.GOOD
    node_id: str = ""
    reactive_kvar: float = 0.0
    def __post_init__(self):
        self.timestamp=_parse_ts(self.timestamp)
        if isinstance(self.quality,str): self.quality=ReadingQuality(self.quality)
        self.energy_kwh=float(self.energy_kwh); self.power_kw=float(self.power_kw)
        self.voltage_v=float(self.voltage_v); self.current_a=float(self.current_a)
        self.power_factor=float(self.power_factor); self.frequency_hz=float(self.frequency_hz)
        self.reactive_kvar=float(self.reactive_kvar)
        if not self.node_id: self.node_id=self.meter_id
    @property
    def apparent_power_kva(self):
        return abs(self.power_kw)/abs(self.power_factor) if self.power_factor else 0.0
    @property
    def is_valid_quality(self): return self.quality in (ReadingQuality.GOOD, ReadingQuality.ESTIMATED)
    def to_dict(self):
        d=asdict(self); d["timestamp"]=self.timestamp.isoformat(); d["quality"]=self.quality.value; return d
    @classmethod
    def from_dict(cls,d):
        d=dict(d); 
        for k in list(d):
            if k not in cls.__dataclass_fields__: d.pop(k)
        return cls(**d)

@dataclass
class GridNode:
    node_id: str; name: str; node_type: NodeType = NodeType.METER
    parent_id: str = ""; capacity_kw: float = 0.0; voltage_kv: float = 0.4
    region: str = "default"; latitude: float = 0.0; longitude: float = 0.0
    tags: list = field(default_factory=list); active: bool = True
    def __post_init__(self):
        if isinstance(self.node_type,str): self.node_type=NodeType(self.node_type)
        self.capacity_kw=float(self.capacity_kw); self.voltage_kv=float(self.voltage_kv)
    def to_dict(self):
        d=asdict(self); d["node_type"]=self.node_type.value; return d
    @classmethod
    def from_dict(cls,d):
        d={k:v for k,v in dict(d).items() if k in cls.__dataclass_fields__}; return cls(**d)

@dataclass
class Feeder:
    feeder_id: str; name: str; substation_id: str=""; capacity_kw: float=1000.0
    length_km: float=0.0; voltage_kv: float=11.0; region: str="default"; customer_count: int=0
    def utilization(self, load_kw): return load_kw/self.capacity_kw if self.capacity_kw else 0.0
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d): return cls(**{k:v for k,v in d.items() if k in cls.__dataclass_fields__})

@dataclass
class Substation:
    substation_id: str; name: str; capacity_mva: float=10.0; voltage_kv: float=33.0
    region: str="default"; feeder_ids: list=field(default_factory=list)
    @property
    def capacity_kw(self): return self.capacity_mva*1000.0
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d): return cls(**{k:v for k,v in d.items() if k in cls.__dataclass_fields__})

@dataclass
class TariffPlan:
    plan_id: str; name: str; base_rate_per_kwh: float=0.20; fixed_charge: float=10.0
    currency: str="USD"; peak_rate_per_kwh: float|None=None; offpeak_rate_per_kwh: float|None=None
    peak_hours: tuple=(17,18,19,20); demand_charge_per_kw: float=0.0; tax_rate: float=0.0
    tiers: list=field(default_factory=list)  # [(limit_kwh_or_None, rate), ...]
    def rate_for_hour(self,hour):
        if self.peak_rate_per_kwh is not None and hour in self.peak_hours: return self.peak_rate_per_kwh
        if self.offpeak_rate_per_kwh is not None and hour not in self.peak_hours: return self.offpeak_rate_per_kwh
        return self.base_rate_per_kwh
    def to_dict(self):
        d=asdict(self); d["peak_hours"]=list(self.peak_hours); return d
    @classmethod
    def from_dict(cls,d):
        d={k:v for k,v in dict(d).items() if k in cls.__dataclass_fields__}
        if "peak_hours" in d: d["peak_hours"]=tuple(d["peak_hours"])
        return cls(**d)

@dataclass
class Alert:
    alert_id: str; node_id: str; severity: Severity; code: str; message: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    value: float|None=None; threshold: float|None=None; acknowledged: bool=False
    def __post_init__(self):
        self.timestamp=_parse_ts(self.timestamp)
        if isinstance(self.severity,str): self.severity=Severity(self.severity)
    def to_dict(self):
        d=asdict(self); d["timestamp"]=self.timestamp.isoformat(); d["severity"]=self.severity.value; return d
