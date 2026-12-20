"""CSV / JSON / JSONL ingestion."""
from __future__ import annotations
import csv, json, io
from .models import MeterReading, GridNode
from .validation import validate_batch

ALIASES={"meter":"meter_id","id":"meter_id","time":"timestamp","ts":"timestamp","kwh":"energy_kwh",
 "kw":"power_kw","voltage":"voltage_v","current":"current_a","pf":"power_factor","freq":"frequency_hz"}

def _normalize(row):
    out={}
    for k,v in row.items():
        key=ALIASES.get(str(k).strip().lower(), str(k).strip())
        out[key]=v
    for k in ("energy_kwh","power_kw","voltage_v","current_a","power_factor","frequency_hz","reactive_kvar"):
        if k in out and out[k] not in (None,""): out[k]=float(out[k])
    return out

def parse_csv_text(text):
    reader=csv.DictReader(io.StringIO(text))
    return [MeterReading.from_dict(_normalize(r)) for r in reader if r]
def parse_json_text(text):
    data=json.loads(text)
    if isinstance(data,dict): data=data.get("readings",[data])
    return [MeterReading.from_dict(_normalize(r)) for r in data]
def parse_jsonl_text(text):
    return [MeterReading.from_dict(_normalize(json.loads(line))) for line in text.splitlines() if line.strip()]
def load_readings(path):
    text=open(path,encoding="utf-8").read()
    p=str(path).lower()
    if p.endswith(".csv"): return parse_csv_text(text)
    if p.endswith(".jsonl") or p.endswith(".ndjson"): return parse_jsonl_text(text)
    return parse_json_text(text)
def load_nodes(path):
    data=json.load(open(path,encoding="utf-8"))
    if isinstance(data,dict): data=data.get("nodes",[])
    return [GridNode.from_dict(r) for r in data]
def ingest(readings, *, strict=False):
    valid,invalid=validate_batch(readings,strict=strict)
    return {"accepted":valid,"rejected":invalid,"accepted_count":len(valid),"rejected_count":len(invalid)}
def readings_to_csv(readings):
    buf=io.StringIO(); fields=["meter_id","timestamp","energy_kwh","power_kw","voltage_v","current_a","power_factor","frequency_hz","quality","node_id"]
    w=csv.DictWriter(buf,fieldnames=fields); w.writeheader()
    for r in readings:
        d=r.to_dict(); w.writerow({k:d.get(k,"") for k in fields})
    return buf.getvalue()
def readings_to_json(readings,indent=2):
    return json.dumps([r.to_dict() for r in readings],indent=indent)
