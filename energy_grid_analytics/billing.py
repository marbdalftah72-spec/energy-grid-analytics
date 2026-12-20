"""Tariff billing: flat, time-of-use, tiered, demand charge, tax."""
from __future__ import annotations
from .models import TariffPlan
from .utils import round_money
from .validation import assert_valid_tariff

def tiered_charge(energy_kwh,tiers):
    """tiers: [(limit_or_None, rate), ...] progressive blocks."""
    remaining=energy_kwh; prev=0.0; total=0.0; breakdown=[]
    for limit,rate in tiers:
        if remaining<=0: break
        block=remaining if limit is None else min(remaining,limit-prev)
        if block>0:
            amt=block*rate; total+=amt
            breakdown.append({"kwh":round(block,6),"rate":rate,"amount":round_money(amt)})
            remaining-=block
        if limit is not None: prev=limit
    return total,breakdown

def bill(readings,plan: TariffPlan):
    assert_valid_tariff(plan)
    energy=sum(r.energy_kwh for r in readings); peak=max([r.power_kw for r in readings],default=0.0)
    breakdown=[]
    if plan.tiers:
        energy_charge,breakdown=tiered_charge(energy,plan.tiers)
    elif plan.peak_rate_per_kwh is not None or plan.offpeak_rate_per_kwh is not None:
        peak_kwh=sum(r.energy_kwh for r in readings if r.timestamp.hour in plan.peak_hours)
        off_kwh=energy-peak_kwh
        peak_amt=peak_kwh*(plan.peak_rate_per_kwh or plan.base_rate_per_kwh)
        off_amt=off_kwh*(plan.offpeak_rate_per_kwh or plan.base_rate_per_kwh)
        energy_charge=peak_amt+off_amt
        breakdown=[{"period":"peak","kwh":round(peak_kwh,6),"rate":plan.peak_rate_per_kwh or plan.base_rate_per_kwh,"amount":round_money(peak_amt)},
                   {"period":"offpeak","kwh":round(off_kwh,6),"rate":plan.offpeak_rate_per_kwh or plan.base_rate_per_kwh,"amount":round_money(off_amt)}]
    else:
        energy_charge=energy*plan.base_rate_per_kwh
        breakdown=[{"period":"all","kwh":round(energy,6),"rate":plan.base_rate_per_kwh,"amount":round_money(energy_charge)}]
    demand_charge=peak*plan.demand_charge_per_kw
    subtotal=energy_charge+demand_charge+plan.fixed_charge
    tax=subtotal*plan.tax_rate; total=subtotal+tax
    return {"plan_id":plan.plan_id,"currency":plan.currency,"energy_kwh":round(energy,6),
      "peak_kw":round(peak,6),"energy_charge":round_money(energy_charge),
      "demand_charge":round_money(demand_charge),"fixed_charge":round_money(plan.fixed_charge),
      "subtotal":round_money(subtotal),"tax":round_money(tax),"total":round_money(total),
      "effective_rate_per_kwh":round(total/energy,6) if energy else 0.0,"breakdown":breakdown}
def bill_by_meter(readings,plan):
    by={}
    for r in readings: by.setdefault(r.meter_id,[]).append(r)
    return {m:bill(rows,plan) for m,rows in sorted(by.items())}
def compare_plans(readings,plans):
    results=[bill(readings,p) for p in plans]
    return sorted(results,key=lambda x:x["total"])
def estimate_monthly(daily_kwh,plan,days=30):
    from .models import MeterReading
    from datetime import datetime,timezone,timedelta
    rows=[MeterReading(meter_id="estimate",timestamp=datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(days=i,hours=12),
                       energy_kwh=daily_kwh,power_kw=daily_kwh/24) for i in range(days)]
    return bill(rows,plan)
def savings(baseline_bill,candidate_bill):
    diff=baseline_bill["total"]-candidate_bill["total"]
    return {"savings":round_money(diff),"savings_pct":round(diff/baseline_bill["total"]*100,2) if baseline_bill["total"] else 0.0}
