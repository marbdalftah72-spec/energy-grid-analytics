"""Numeric and time helpers (stdlib only)."""
from __future__ import annotations
import math, statistics
from datetime import datetime, timedelta, timezone

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def median(xs): return statistics.median(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
def percentile(xs,p):
    if not xs: return 0.0
    s=sorted(xs); k=(len(s)-1)*(p/100.0); f=math.floor(k); c=math.ceil(k)
    if f==c: return s[int(k)]
    return s[f]*(c-k)+s[c]*(k-f)
def clamp(v,lo,hi): return max(lo,min(hi,v))
def safe_div(a,b,default=0.0): return a/b if b else default
def round_money(v): return round(float(v)+1e-9,2)
def parse_timestamp(v):
    if isinstance(v,datetime): return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    dt=datetime.fromisoformat(str(v).replace("Z","+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
def hour_bucket(dt): return dt.replace(minute=0,second=0,microsecond=0)
def day_bucket(dt): return dt.replace(hour=0,minute=0,second=0,microsecond=0)
def month_key(dt): return f"{dt.year:04d}-{dt.month:02d}"
def iter_hours(start,end):
    cur=hour_bucket(start); end=hour_bucket(end)
    while cur<=end:
        yield cur; cur+=timedelta(hours=1)
def linear_regression(xs,ys):
    n=len(xs)
    if n<2: return (0.0, ys[0] if ys else 0.0)
    mx,my=mean(xs),mean(ys)
    den=sum((x-mx)**2 for x in xs)
    slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/den if den else 0.0
    return slope, my-slope*mx
def r_squared(xs,ys):
    if len(xs)<2: return 0.0
    slope,intercept=linear_regression(xs,ys); my=mean(ys)
    ss_tot=sum((y-my)**2 for y in ys); ss_res=sum((y-(slope*x+intercept))**2 for x,y in zip(xs,ys))
    return 1-ss_res/ss_tot if ss_tot else 0.0
def slugify(s):
    out=[]
    for ch in str(s).lower():
        out.append(ch if ch.isalnum() else "-")
    return "-".join(p for p in "".join(out).split("-") if p) or "item"
