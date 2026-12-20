"""Capacity, loading, headroom and network topology analysis."""
from __future__ import annotations
from .models import GridNode, NodeType, Alert, Severity
from .utils import safe_div
from .config import GridConfig
import uuid
from datetime import datetime,timezone

def utilization(load_kw,capacity_kw): return safe_div(load_kw,capacity_kw)
def headroom(load_kw,capacity_kw):
    return {"load_kw":load_kw,"capacity_kw":capacity_kw,"headroom_kw":round(capacity_kw-load_kw,6),
            "utilization_pct":round(utilization(load_kw,capacity_kw)*100,2),
            "status":"overloaded" if load_kw>capacity_kw else "warning" if utilization(load_kw,capacity_kw)>=0.85 else "ok"}
def node_loading(nodes,readings):
    loads={}
    for r in readings: loads[r.node_id]=max(loads.get(r.node_id,0.0),r.power_kw)
    out=[]
    for n in nodes:
        load=loads.get(n.node_id,0.0)
        out.append({"node_id":n.node_id,"name":n.name,"type":n.node_type.value,**headroom(load,n.capacity_kw)})
    return sorted(out,key=lambda x:-x["utilization_pct"])
def overload_alerts(nodes,readings,config=None):
    cfg=config or GridConfig(); alerts=[]
    for row in node_loading(nodes,readings):
        if row["utilization_pct"]>=cfg.overload_critical_pct:
            sev,code=Severity.CRITICAL,"OVERLOAD_CRITICAL"
        elif row["utilization_pct"]>=cfg.overload_warning_pct:
            sev,code=Severity.WARNING,"OVERLOAD_WARNING"
        else: continue
        alerts.append(Alert(alert_id=uuid.uuid4().hex[:12],node_id=row["node_id"],severity=sev,code=code,
            message=f"{row['name']} at {row['utilization_pct']}% of capacity",
            timestamp=datetime.now(timezone.utc),value=row["utilization_pct"],threshold=cfg.overload_warning_pct))
    return alerts
def children_map(nodes):
    m={}
    for n in nodes: m.setdefault(n.parent_id,[]).append(n.node_id)
    return m
def descendants(nodes,root_id):
    cmap=children_map(nodes); out=[]; stack=list(cmap.get(root_id,[]))
    while stack:
        cur=stack.pop(); out.append(cur); stack.extend(cmap.get(cur,[]))
    return out
def ancestors(nodes,node_id):
    by={n.node_id:n for n in nodes}; out=[]; cur=by.get(node_id)
    seen=set()
    while cur and cur.parent_id and cur.parent_id not in seen:
        seen.add(cur.parent_id); out.append(cur.parent_id); cur=by.get(cur.parent_id)
    return out
def topology_issues(nodes):
    ids={n.node_id for n in nodes}; issues=[]
    for n in nodes:
        if n.parent_id and n.parent_id not in ids: issues.append({"node_id":n.node_id,"issue":"missing parent "+n.parent_id})
        if n.node_id in ancestors(nodes,n.node_id): issues.append({"node_id":n.node_id,"issue":"cycle detected"})
    dup=[i for i in ids if sum(1 for n in nodes if n.node_id==i)>1]
    for d in dup: issues.append({"node_id":d,"issue":"duplicate node_id"})
    return issues
def capacity_by_region(nodes):
    out={}
    for n in nodes: out[n.region]=out.get(n.region,0.0)+n.capacity_kw
    return {k:round(v,6) for k,v in sorted(out.items())}
def capacity_by_type(nodes):
    out={}
    for n in nodes: out[n.node_type.value]=out.get(n.node_type.value,0.0)+n.capacity_kw
    return {k:round(v,6) for k,v in sorted(out.items())}
def hosting_capacity(capacity_kw,existing_peak_kw,margin_pct=20.0):
    usable=capacity_kw*(1-margin_pct/100)
    return {"usable_kw":round(usable,6),"available_kw":round(max(0.0,usable-existing_peak_kw),6)}
def n_minus_one(capacity_kw, largest_unit_kw, load_kw):
    remaining=capacity_kw-largest_unit_kw
    return {"remaining_capacity_kw":remaining,"load_kw":load_kw,"secure":remaining>=load_kw,
            "shortfall_kw":round(max(0.0,load_kw-remaining),6)}
