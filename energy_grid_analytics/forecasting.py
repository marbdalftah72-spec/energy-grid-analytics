"""Forecasting: moving average, exponential smoothing, trend, seasonal-naive."""
from __future__ import annotations
from datetime import timedelta
from .utils import mean, linear_regression, r_squared

def moving_average_forecast(values,horizon=24,window=24):
    if not values: return [0.0]*horizon
    base=mean(values[-window:]); return [round(base,6)]*horizon
def exponential_smoothing(values,alpha=0.3):
    if not values: return []
    if not (0<alpha<=1): raise ValueError("alpha must be in (0,1]")
    out=[values[0]]
    for v in values[1:]: out.append(alpha*v+(1-alpha)*out[-1])
    return out
def exponential_forecast(values,horizon=24,alpha=0.3):
    if not values: return [0.0]*horizon
    last=exponential_smoothing(values,alpha)[-1]; return [round(last,6)]*horizon
def trend_forecast(values,horizon=24):
    xs=list(range(len(values))); slope,intercept=linear_regression(xs,values)
    return [round(max(0.0,slope*(len(values)+i)+intercept),6) for i in range(horizon)]
def seasonal_naive(values,horizon=24,season=24):
    if not values: return [0.0]*horizon
    if len(values)<season: return moving_average_forecast(values,horizon,len(values))
    base=values[-season:]; return [round(base[i%season],6) for i in range(horizon)]
def holt_forecast(values,horizon=24,alpha=0.4,beta=0.2):
    if len(values)<2: return moving_average_forecast(values,horizon,1)
    level,trend=values[0],values[1]-values[0]
    for v in values[1:]:
        prev=level; level=alpha*v+(1-alpha)*(level+trend); trend=beta*(level-prev)+(1-beta)*trend
    return [round(max(0.0,level+(i+1)*trend),6) for i in range(horizon)]
METHODS={"moving_average":moving_average_forecast,"exponential":exponential_forecast,
 "trend":trend_forecast,"seasonal_naive":seasonal_naive,"holt":holt_forecast}
def forecast(values,horizon=24,method="seasonal_naive",**kw):
    if method not in METHODS: raise ValueError(f"unknown method {method}; choose {sorted(METHODS)}")
    try: return METHODS[method](values,horizon,**kw)
    except TypeError: return METHODS[method](values,horizon)
def forecast_readings(readings,horizon=24,method="seasonal_naive",field="power_kw"):
    rows=sorted(readings,key=lambda r:r.timestamp); vals=[getattr(r,field) for r in rows]
    preds=forecast(vals,horizon,method)
    start=rows[-1].timestamp if rows else None
    out=[]
    for i,p in enumerate(preds):
        ts=(start+timedelta(hours=i+1)).isoformat() if start else None
        out.append({"step":i+1,"timestamp":ts,"predicted_kw":p,"method":method})
    return out
def evaluate(actual,predicted):
    n=min(len(actual),len(predicted))
    if n==0: return {"mae":0.0,"rmse":0.0,"mape_pct":0.0,"bias":0.0,"n":0}
    errs=[predicted[i]-actual[i] for i in range(n)]
    mae=mean([abs(e) for e in errs]); rmse=(mean([e*e for e in errs]))**0.5
    mape=mean([abs(errs[i]/actual[i])*100 for i in range(n) if actual[i]!=0]) if any(actual[:n]) else 0.0
    return {"mae":round(mae,6),"rmse":round(rmse,6),"mape_pct":round(mape,4),"bias":round(mean(errs),6),"n":n}
def backtest(values,method="seasonal_naive",holdout=24,**kw):
    if len(values)<=holdout: raise ValueError("not enough data for holdout")
    train,test=values[:-holdout],values[-holdout:]
    pred=forecast(train,holdout,method,**kw)
    result=evaluate(test,pred); result["method"]=method; return result
def trend_info(values):
    xs=list(range(len(values))); slope,intercept=linear_regression(xs,values)
    return {"slope_per_step":round(slope,6),"intercept":round(intercept,6),"r_squared":round(r_squared(xs,values),6)}
