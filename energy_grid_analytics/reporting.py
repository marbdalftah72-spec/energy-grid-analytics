"""Text, Markdown, HTML and JSON reporting."""
from __future__ import annotations
import html, json
from .aggregation import summarize, hourly_profile, top_consumers, carbon_emissions
from .utils import slugify

def _fmt(v):
    return f"{v:,.2f}" if isinstance(v,(int,float)) else str(v)
def text_report(readings,title="Energy Grid Report",alerts=None,bill_data=None):
    s=summarize(readings); lines=[title,"="*len(title),f"Readings: {s['count']}",f"Meters: {s['meters']}",
      f"Total energy: {_fmt(s['total_energy_kwh'])} kWh",f"Peak demand: {_fmt(s['peak_kw'])} kW",
      f"Average power: {_fmt(s['avg_kw'])} kW",f"Load factor: {s['load_factor']:.3f}",
      f"Avg voltage: {_fmt(s['avg_voltage_v'])} V",f"Avg power factor: {s['avg_power_factor']:.3f}"]
    if alerts is not None: lines.append(f"Alerts: {len(alerts)}")
    if bill_data: lines.append(f"Bill total: {bill_data['currency']} {_fmt(bill_data['total'])}")
    lines.append("Top consumers:")
    for t in top_consumers(readings,5): lines.append(f"  {t['meter_id']}: {_fmt(t['energy_kwh'])} kWh")
    return "\n".join(lines)+"\n"
def markdown_report(readings,title="Energy Grid Report",alerts=None,bill_data=None,forecast=None):
    s=summarize(readings); lines=[f"# {title}","","## Summary","",
      "| Metric | Value |","|---|---|",
      f"| Readings | {s['count']} |",f"| Meters | {s['meters']} |",
      f"| Total energy (kWh) | {_fmt(s['total_energy_kwh'])} |",
      f"| Peak demand (kW) | {_fmt(s['peak_kw'])} |",f"| Average power (kW) | {_fmt(s['avg_kw'])} |",
      f"| Load factor | {s['load_factor']:.3f} |",f"| Avg voltage (V) | {_fmt(s['avg_voltage_v'])} |",
      f"| Avg power factor | {s['avg_power_factor']:.3f} |","",
      "## Hourly profile (avg kW)","","| Hour | Avg kW |","|---|---|"]
    for h,v in hourly_profile(readings).items(): lines.append(f"| {h:02d}:00 | {_fmt(v)} |")
    lines+=["","## Top consumers","","| Meter | kWh |","|---|---|"]
    for t in top_consumers(readings,10): lines.append(f"| {t['meter_id']} | {_fmt(t['energy_kwh'])} |")
    co2=carbon_emissions(s["total_energy_kwh"])
    lines+=["",f"Estimated emissions: **{_fmt(co2['co2_kg'])} kg CO2**",""]
    if bill_data: lines+=[f"## Billing","","" f"Total: **{bill_data['currency']} {_fmt(bill_data['total'])}**",""]
    if alerts is not None:
        lines+=["## Alerts","",f"Total alerts: {len(alerts)}",""]
        for a in alerts[:20]:
            d=a.to_dict() if hasattr(a,"to_dict") else a
            lines.append(f"- [{d['severity']}] {d['code']} @ {d['node_id']}: {d['message']}")
        lines.append("")
    if forecast:
        lines+=["## Forecast","","| Step | Timestamp | Predicted kW |","|---|---|---|"]
        for f in forecast[:24]: lines.append(f"| {f['step']} | {f.get('timestamp') or ''} | {_fmt(f['predicted_kw'])} |")
        lines.append("")
    return "\n".join(lines)
def html_report(readings,title="Energy Grid Report",alerts=None,bill_data=None):
    md_title=html.escape(title); s=summarize(readings)
    rows="".join(f"<tr><td>{html.escape(t['meter_id'])}</td><td>{_fmt(t['energy_kwh'])}</td></tr>" for t in top_consumers(readings,10))
    alert_html=f"<p>Alerts: {len(alerts)}</p>" if alerts is not None else ""
    bill_html=f"<p>Bill total: {html.escape(bill_data['currency'])} {_fmt(bill_data['total'])}</p>" if bill_data else ""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{md_title}</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:.4rem .8rem}}</style></head>
<body><h1>{md_title}</h1><p>Readings: {s['count']} | Meters: {s['meters']}</p>
<p>Total energy: {_fmt(s['total_energy_kwh'])} kWh | Peak: {_fmt(s['peak_kw'])} kW | Load factor: {s['load_factor']:.3f}</p>
{alert_html}{bill_html}<h2>Top consumers</h2><table><tr><th>Meter</th><th>kWh</th></tr>{rows}</table></body></html>"""
def json_report(readings,alerts=None,bill_data=None,forecast=None):
    data={"summary":summarize(readings),"hourly_profile":hourly_profile(readings),
          "top_consumers":top_consumers(readings,10)}
    if alerts is not None: data["alerts"]=[a.to_dict() if hasattr(a,"to_dict") else a for a in alerts]
    if bill_data: data["billing"]=bill_data
    if forecast: data["forecast"]=forecast
    return json.dumps(data,indent=2,default=str)
def report_filename(title,ext): return f"{slugify(title)}.{ext.lstrip('.')}"
