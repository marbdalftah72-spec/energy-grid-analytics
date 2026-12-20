"""Runnable example: seed demo data, bill it, forecast, print a report."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from energy_grid_analytics import EnergyGridService
from energy_grid_analytics.models import TariffPlan

def main():
    svc = EnergyGridService()
    print(svc.seed_demo(meters=5, days=7))
    svc.add_tariff(TariffPlan("tou", "Time of use", peak_rate_per_kwh=0.35,
                              offpeak_rate_per_kwh=0.12, fixed_charge=9.0, tax_rate=0.05))
    print("Bill:", svc.bill(plan_id="tou"))
    print("Forecast (first 3):", svc.forecast(horizon=24)[:3])
    svc.run_alert_rules()
    print("Alerts:", svc.alert_summary())
    print(svc.report(fmt="text"))
    svc.close()

if __name__ == "__main__":
    main()
