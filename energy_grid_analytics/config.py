"""Configuration with environment overrides."""
from __future__ import annotations
import os, json
from dataclasses import dataclass, asdict

@dataclass
class GridConfig:
    nominal_voltage_v: float=230.0; nominal_frequency_hz: float=50.0
    voltage_tolerance_pct: float=10.0; frequency_tolerance_hz: float=0.5
    overload_warning_pct: float=85.0; overload_critical_pct: float=100.0
    anomaly_z_threshold: float=3.0; min_power_factor: float=0.85
    currency: str="USD"; timezone_name: str="UTC"; retention_days: int=365
    def validate(self):
        errs=[]
        if self.nominal_voltage_v<=0: errs.append("nominal_voltage_v must be > 0")
        if not (0<self.overload_warning_pct<=self.overload_critical_pct): errs.append("overload thresholds invalid")
        if self.anomaly_z_threshold<=0: errs.append("anomaly_z_threshold must be > 0")
        return errs
    @classmethod
    def from_env(cls,prefix="GRID_"):
        kw={}
        for f in cls.__dataclass_fields__:
            v=os.environ.get(prefix+f.upper())
            if v is not None:
                cur=getattr(cls(),f)
                kw[f]=type(cur)(v) if not isinstance(cur,str) else v
        return cls(**kw)
    @classmethod
    def from_json(cls,path):
        with open(path,encoding="utf-8") as fh: data=json.load(fh)
        return cls(**{k:v for k,v in data.items() if k in cls.__dataclass_fields__})
    def to_dict(self): return asdict(self)
    def save_json(self,path):
        with open(path,"w",encoding="utf-8") as fh: json.dump(self.to_dict(),fh,indent=2)
