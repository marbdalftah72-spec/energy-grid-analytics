"""Command-line interface: python -m energy_grid_analytics <command>."""
from __future__ import annotations
import argparse, json, sys
from .api import EnergyGridService, dispatch
from .models import TariffPlan
from .simulation import generate_readings
from .ingestion import readings_to_csv, readings_to_json

def build_parser():
    p=argparse.ArgumentParser(prog="energy-grid",description="Energy Grid Analytics CLI")
    sub=p.add_subparsers(dest="command",required=True)
    d=sub.add_parser("demo",help="seed synthetic data and print summary/report")
    d.add_argument("--meters",type=int,default=5); d.add_argument("--days",type=int,default=7)
    d.add_argument("--format",choices=["text","markdown","html","json"],default="text")
    d.add_argument("--seed",type=int,default=42)
    for name in ("summary","forecast","bill","alerts","anomalies","loading","health"):
        s=sub.add_parser(name); s.add_argument("--input",help="CSV/JSON/JSONL readings file")
        s.add_argument("--meters",type=int,default=5); s.add_argument("--days",type=int,default=7)
        if name=="forecast":
            s.add_argument("--horizon",type=int,default=24)
            s.add_argument("--method",default="seasonal_naive")
        if name=="bill":
            s.add_argument("--rate",type=float,default=0.20); s.add_argument("--fixed",type=float,default=10.0)
    g=sub.add_parser("generate",help="write synthetic readings to stdout")
    g.add_argument("--meters",type=int,default=3); g.add_argument("--days",type=int,default=2)
    g.add_argument("--format",choices=["csv","json"],default="csv"); g.add_argument("--seed",type=int,default=42)
    r=sub.add_parser("report",help="render a report from a file or demo data")
    r.add_argument("--input"); r.add_argument("--format",choices=["text","markdown","html","json"],default="markdown")
    r.add_argument("--output"); r.add_argument("--title",default="Energy Grid Report")
    return p

def _service(args):
    svc=EnergyGridService()
    if getattr(args,"input",None): svc.load_file(args.input)
    else: svc.seed_demo(meters=getattr(args,"meters",5),days=getattr(args,"days",7),seed=getattr(args,"seed",42))
    return svc

def main(argv=None):
    args=build_parser().parse_args(argv)
    if args.command=="generate":
        rows=generate_readings(meters=args.meters,days=args.days,seed=args.seed)
        print(readings_to_csv(rows) if args.format=="csv" else readings_to_json(rows)); return 0
    svc=_service(args)
    try:
        if args.command in ("demo","report"):
            out=svc.report(fmt=args.format,title=getattr(args,"title","Energy Grid Report"))
            if getattr(args,"output",None):
                open(args.output,"w",encoding="utf-8").write(out); print(f"Wrote {args.output}")
            else: print(out)
        elif args.command=="forecast":
            print(json.dumps(svc.forecast(horizon=args.horizon,method=args.method),indent=2))
        elif args.command=="bill":
            plan=TariffPlan("cli","CLI plan",base_rate_per_kwh=args.rate,fixed_charge=args.fixed,
                            peak_rate_per_kwh=args.rate*1.5,offpeak_rate_per_kwh=args.rate*0.8)
            print(json.dumps(svc.bill(plan=plan),indent=2))
        elif args.command=="alerts":
            svc.run_alert_rules(); print(json.dumps({"summary":svc.alert_summary(),"alerts":svc.list_alerts()[:50]},indent=2,default=str))
        else:
            print(json.dumps(dispatch(svc,args.command),indent=2,default=str))
    finally:
        svc.close()
    return 0
if __name__=="__main__": sys.exit(main())
