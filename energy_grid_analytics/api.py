"""API-like service facade (in-process; no network server required)."""
from __future__ import annotations
from .models import TariffPlan
from .config import GridConfig
from .validation import validate_batch, quality_score, assert_valid_node, assert_valid_tariff
from . import aggregation, forecasting, billing, anomaly, capacity, reporting
from .alerts import AlertStore, evaluate_rules, dedupe_alerts
from .cleaning import dedupe, fill_gaps, resample_hourly, detect_gaps
from .ingestion import load_readings, ingest
from .persistence import GridDatabase
from .simulation import generate_readings, generate_network

class EnergyGridService:
    """Stateful facade combining ingestion, analytics, billing, alerts, persistence."""
    def __init__(self,config=None,db_path=":memory:"):
        self.config=config or GridConfig(); self.readings=[]; self.nodes=[]
        self.tariffs={}; self.alerts=AlertStore(); self.db=GridDatabase(db_path)
    # --- ingestion ---
    def add_readings(self,readings,strict=False):
        result=ingest(readings,strict=strict); accepted=dedupe(self.readings+result["accepted"])
        self.readings=accepted; self.db.insert_readings(result["accepted"])
        return {"accepted":result["accepted_count"],"rejected":result["rejected_count"],
                "total_stored":len(self.readings),
                "errors":[e for _,e in result["rejected"]]}
    def load_file(self,path,**kw): return self.add_readings(load_readings(path),**kw)
    def add_node(self,node):
        assert_valid_node(node); self.nodes=[n for n in self.nodes if n.node_id!=node.node_id]+[node]
        self.db.insert_nodes([node]); return node.to_dict()
    def add_nodes(self,nodes):
        for n in nodes: self.add_node(n)
        return len(nodes)
    def add_tariff(self,plan):
        assert_valid_tariff(plan); self.tariffs[plan.plan_id]=plan; return plan.to_dict()
    def seed_demo(self,meters=5,days=7,seed=42):
        self.add_nodes(generate_network())
        return self.add_readings(generate_readings(meters=meters,days=days,seed=seed))
    # --- queries ---
    def readings_for(self,meter_id=None,start=None,end=None):
        out=self.readings
        if meter_id: out=[r for r in out if r.meter_id==meter_id]
        if start: out=[r for r in out if r.timestamp>=start]
        if end: out=[r for r in out if r.timestamp<=end]
        return out
    def summary(self,**kw): return aggregation.summarize(self.readings_for(**kw))
    def hourly_profile(self,**kw): return aggregation.hourly_profile(self.readings_for(**kw))
    def top_consumers(self,n=10,**kw): return aggregation.top_consumers(self.readings_for(**kw),n)
    def quality(self): return {"quality_score":quality_score(self.readings),"gaps":detect_gaps(self.readings)}
    def clean(self,fill=False):
        self.readings=dedupe(self.readings)
        if fill: self.readings=fill_gaps(self.readings)
        self.readings=resample_hourly(self.readings) if False else self.readings
        return len(self.readings)
    # --- analytics ---
    def forecast(self,horizon=24,method="seasonal_naive",meter_id=None):
        return forecasting.forecast_readings(self.readings_for(meter_id=meter_id),horizon,method)
    def backtest(self,method="seasonal_naive",holdout=24,meter_id=None):
        vals=[r.power_kw for r in sorted(self.readings_for(meter_id=meter_id),key=lambda r:r.timestamp)]
        return forecasting.backtest(vals,method,holdout)
    def anomalies(self,threshold=None):
        return {"zscore":anomaly.zscore_anomalies(self.readings,threshold=threshold or self.config.anomaly_z_threshold),
                "iqr":anomaly.iqr_outliers(self.readings),"sudden_changes":anomaly.sudden_changes(self.readings),
                "flatlines":anomaly.flatline_detection(self.readings)}
    def loading(self): return capacity.node_loading(self.nodes,self.readings)
    def run_alert_rules(self):
        found=dedupe_alerts(evaluate_rules(self.readings,self.nodes,self.config))
        self.alerts.add_many(found); self.db.insert_alerts(found)
        return [a.to_dict() for a in found]
    def list_alerts(self,**kw): return [a.to_dict() for a in self.alerts.list(**kw)]
    def acknowledge_alert(self,alert_id): return self.alerts.acknowledge(alert_id)
    def alert_summary(self): return self.alerts.summary()
    # --- billing ---
    def bill(self,plan_id=None,plan=None,meter_id=None):
        plan=plan or self.tariffs.get(plan_id) or TariffPlan("default","Default")
        return billing.bill(self.readings_for(meter_id=meter_id),plan)
    def bill_by_meter(self,plan_id=None,plan=None):
        plan=plan or self.tariffs.get(plan_id) or TariffPlan("default","Default")
        return billing.bill_by_meter(self.readings,plan)
    def compare_plans(self,plans): return billing.compare_plans(self.readings,plans)
    # --- reporting / health ---
    def report(self,fmt="markdown",title="Energy Grid Report",plan_id=None):
        bill_data=self.bill(plan_id=plan_id) if self.readings else None
        alerts=self.alerts.list()
        if fmt=="text": return reporting.text_report(self.readings,title,alerts,bill_data)
        if fmt=="html": return reporting.html_report(self.readings,title,alerts,bill_data)
        if fmt=="json": return reporting.json_report(self.readings,alerts,bill_data,self.forecast() if len(self.readings)>=24 else None)
        return reporting.markdown_report(self.readings,title,alerts,bill_data)
    def health(self):
        return {"status":"ok","readings":len(self.readings),"nodes":len(self.nodes),
                "tariffs":sorted(self.tariffs),"alerts":self.alerts.summary(),"db":self.db.counts(),
                "config":self.config.to_dict()}
    def close(self): self.db.close()

# Dict-style router: an API-like interface without a web framework.
def dispatch(service,action,params=None):
    params=params or {}
    routes={"health":lambda:service.health(),"summary":lambda:service.summary(**params),
      "hourly_profile":lambda:service.hourly_profile(),"top_consumers":lambda:service.top_consumers(**params),
      "forecast":lambda:service.forecast(**params),"anomalies":lambda:service.anomalies(**params),
      "loading":lambda:service.loading(),"bill":lambda:service.bill(**params),
      "alerts":lambda:service.list_alerts(**params),"run_alerts":lambda:service.run_alert_rules(),
      "quality":lambda:service.quality(),"report":lambda:service.report(**params)}
    if action not in routes: return {"error":f"unknown action {action}","actions":sorted(routes)}
    try: return {"ok":True,"action":action,"result":routes[action]()}
    except Exception as exc: return {"ok":False,"action":action,"error":str(exc)}
