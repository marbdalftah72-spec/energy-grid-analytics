"""Persistence: JSON files and SQLite (stdlib)."""
from __future__ import annotations
import json, sqlite3, os
from .models import MeterReading, GridNode, Alert

def save_json(path,data):
    os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True)
    with open(path,"w",encoding="utf-8") as fh: json.dump(data,fh,indent=2,default=str)
    return path
def load_json(path):
    with open(path,encoding="utf-8") as fh: return json.load(fh)
def save_readings_json(path,readings): return save_json(path,[r.to_dict() for r in readings])
def load_readings_json(path): return [MeterReading.from_dict(d) for d in load_json(path)]
def save_nodes_json(path,nodes): return save_json(path,[n.to_dict() for n in nodes])
def load_nodes_json(path): return [GridNode.from_dict(d) for d in load_json(path)]

class GridDatabase:
    """SQLite store for readings, nodes and alerts."""
    def __init__(self,path=":memory:"):
        self.path=path; self.conn=sqlite3.connect(path); self.conn.row_factory=sqlite3.Row; self._init()
    def _init(self):
        c=self.conn
        c.execute("""CREATE TABLE IF NOT EXISTS readings(meter_id TEXT,timestamp TEXT,energy_kwh REAL,
          power_kw REAL,voltage_v REAL,current_a REAL,power_factor REAL,frequency_hz REAL,quality TEXT,node_id TEXT,
          PRIMARY KEY(meter_id,timestamp))""")
        c.execute("""CREATE TABLE IF NOT EXISTS nodes(node_id TEXT PRIMARY KEY,name TEXT,node_type TEXT,
          parent_id TEXT,capacity_kw REAL,voltage_kv REAL,region TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS alerts(alert_id TEXT PRIMARY KEY,node_id TEXT,severity TEXT,
          code TEXT,message TEXT,timestamp TEXT,acknowledged INTEGER)""")
        c.commit()
    def insert_readings(self,readings):
        rows=[(r.meter_id,r.timestamp.isoformat(),r.energy_kwh,r.power_kw,r.voltage_v,r.current_a,
               r.power_factor,r.frequency_hz,r.quality.value,r.node_id) for r in readings]
        self.conn.executemany("INSERT OR REPLACE INTO readings VALUES (?,?,?,?,?,?,?,?,?,?)",rows)
        self.conn.commit(); return len(rows)
    def insert_nodes(self,nodes):
        rows=[(n.node_id,n.name,n.node_type.value,n.parent_id,n.capacity_kw,n.voltage_kv,n.region) for n in nodes]
        self.conn.executemany("INSERT OR REPLACE INTO nodes VALUES (?,?,?,?,?,?,?)",rows)
        self.conn.commit(); return len(rows)
    def insert_alerts(self,alerts):
        rows=[(a.alert_id,a.node_id,a.severity.value,a.code,a.message,a.timestamp.isoformat(),int(a.acknowledged)) for a in alerts]
        self.conn.executemany("INSERT OR REPLACE INTO alerts VALUES (?,?,?,?,?,?,?)",rows)
        self.conn.commit(); return len(rows)
    def query_readings(self,meter_id=None,start=None,end=None,limit=100000):
        sql="SELECT * FROM readings WHERE 1=1"; args=[]
        if meter_id: sql+=" AND meter_id=?"; args.append(meter_id)
        if start: sql+=" AND timestamp>=?"; args.append(str(start))
        if end: sql+=" AND timestamp<=?"; args.append(str(end))
        sql+=" ORDER BY timestamp LIMIT ?"; args.append(int(limit))
        return [MeterReading.from_dict(dict(r)) for r in self.conn.execute(sql,args)]
    def query_nodes(self):
        return [GridNode.from_dict(dict(r)) for r in self.conn.execute("SELECT * FROM nodes ORDER BY node_id")]
    def counts(self):
        return {t:self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("readings","nodes","alerts")}
    def total_energy(self):
        v=self.conn.execute("SELECT COALESCE(SUM(energy_kwh),0) FROM readings").fetchone()[0]; return float(v)
    def delete_readings_before(self,cutoff):
        cur=self.conn.execute("DELETE FROM readings WHERE timestamp<?",(str(cutoff),)); self.conn.commit(); return cur.rowcount
    def close(self): self.conn.close()
    def __enter__(self): return self
    def __exit__(self,*exc): self.close()
