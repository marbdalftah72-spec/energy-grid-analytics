"""Alert store, rules engine and acknowledgement workflow."""
from __future__ import annotations
import uuid
from datetime import datetime,timezone
from .models import Alert, Severity
from .anomaly import power_quality_alerts, zscore_anomalies
from .capacity import overload_alerts

class AlertStore:
    def __init__(self): self._alerts={}
    def add(self,alert): self._alerts[alert.alert_id]=alert; return alert
    def add_many(self,alerts):
        for a in alerts: self.add(a)
        return len(alerts)
    def get(self,alert_id): return self._alerts.get(alert_id)
    def list(self,severity=None,node_id=None,acknowledged=None):
        out=list(self._alerts.values())
        if severity: out=[a for a in out if a.severity==Severity(severity)]
        if node_id: out=[a for a in out if a.node_id==node_id]
        if acknowledged is not None: out=[a for a in out if a.acknowledged==acknowledged]
        return sorted(out,key=lambda a:a.timestamp)
    def acknowledge(self,alert_id):
        a=self._alerts.get(alert_id)
        if not a: return False
        a.acknowledged=True; return True
    def acknowledge_all(self):
        for a in self._alerts.values(): a.acknowledged=True
        return len(self._alerts)
    def summary(self):
        out={"total":len(self._alerts),"info":0,"warning":0,"critical":0,"unacknowledged":0}
        for a in self._alerts.values():
            out[a.severity.value]+=1
            if not a.acknowledged: out["unacknowledged"]+=1
        return out
    def clear(self): self._alerts.clear()

def evaluate_rules(readings,nodes=None,config=None):
    alerts=power_quality_alerts(readings,config)
    if nodes: alerts+=overload_alerts(nodes,readings,config)
    for anom in zscore_anomalies(readings):
        alerts.append(Alert(alert_id=uuid.uuid4().hex[:12],node_id=anom["meter_id"],severity=Severity.WARNING,
            code="STATISTICAL_ANOMALY",message=f"Power {anom['value']} kW z={anom['z_score']}",
            timestamp=anom["timestamp"],value=anom["value"]))
    return alerts

def dedupe_alerts(alerts):
    seen=set(); out=[]
    for a in alerts:
        key=(a.node_id,a.code,a.timestamp.isoformat())
        if key not in seen: seen.add(key); out.append(a)
    return out
