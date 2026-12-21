# Energy Grid Analytics

A runnable **Python standard-library-only** platform for electricity-grid
telemetry analytics: ingestion, validation, cleaning, aggregation KPIs,
forecasting, anomaly and power-quality detection, capacity/loading analysis,
tariff billing, alerting, persistence (JSON + SQLite), synthetic-data
simulation, and text/Markdown/HTML/JSON reporting — with both a CLI and an
API-like in-process service facade.

No third-party packages, no network calls. Python 3.10+.

## Quick start

```bash
cd project29-energy-grid-analytics
python -m energy_grid_analytics demo
python -m energy_grid_analytics demo --format markdown --meters 10 --days 14
python -m energy_grid_analytics summary
python -m energy_grid_analytics forecast --horizon 24 --method seasonal_naive
python -m energy_grid_analytics bill --rate 0.25
python -m energy_grid_analytics alerts
python -m energy_grid_analytics generate --format csv > sample.csv
python -m energy_grid_analytics report --input sample.csv --format html --output report.html
python -m unittest discover -s tests -v
```

## Python API

```python
from energy_grid_analytics import EnergyGridService
from energy_grid_analytics.models import TariffPlan
from energy_grid_analytics.api import dispatch

svc = EnergyGridService()
svc.seed_demo(meters=5, days=7)          # deterministic synthetic data
print(svc.summary())                     # KPIs: energy, peak, load factor...
print(svc.forecast(horizon=24))          # seasonal-naive forecast
svc.add_tariff(TariffPlan("tou", "Time of use", peak_rate_per_kwh=0.35,
                          offpeak_rate_per_kwh=0.12, fixed_charge=9.0))
print(svc.bill(plan_id="tou"))
svc.run_alert_rules(); print(svc.alert_summary())
print(svc.report(fmt="markdown"))
print(dispatch(svc, "health"))           # API-like dict router
```

Load real data from CSV/JSON/JSONL (`meter_id,timestamp,energy_kwh,power_kw,...`):

```python
svc.load_file("readings.csv")
```

## Subsystems (modules)

| Module | Responsibility |
|---|---|
| `models` | MeterReading, GridNode, Feeder, Substation, TariffPlan, Alert |
| `validation` | Reading/node/tariff rules, batch validation, quality score |
| `config` | GridConfig thresholds, env/JSON loading |
| `ingestion` | CSV/JSON/JSONL parsing, aliases, export |
| `cleaning` | Dedupe, gap detection/fill, outlier clipping, hourly resampling |
| `aggregation` | KPIs, hourly/daily/monthly/meter rollups, profiles, losses, CO2 |
| `forecasting` | Moving average, exponential, Holt, trend, seasonal-naive, backtest |
| `anomaly` | Z-score, IQR, sudden change, flatline, power-quality alerts |
| `billing` | Flat / time-of-use / tiered tariffs, demand charge, tax, comparison |
| `capacity` | Utilization, headroom, overloads, topology, N-1, hosting capacity |
| `alerts` | Alert store, rules engine, acknowledgement workflow |
| `persistence` | JSON files + SQLite store |
| `reporting` | Text / Markdown / HTML / JSON reports |
| `simulation` | Deterministic synthetic readings/network, solar + battery dispatch |
| `api` | `EnergyGridService` facade + `dispatch()` router |
| `cli` | `python -m energy_grid_analytics ...` commands |
| `utils` | Statistics and time helpers |

## Documentation

See `docs/` — architecture, data formats, CLI reference, API reference,
forecasting/billing notes, and operations.

## Tests

```bash
python -m unittest discover -s tests -v
```

50+ unit tests cover every subsystem. License: MIT (see `LICENSE`).


---

## 🖼️ Project Snapshot

![Energy Grid Analytics cover](https://capsule-render.vercel.app/api?type=waving&color=0:f7971e,100:ffd200&height=160&section=header&text=Energy%20Grid%20Analytics&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Energy Grid Analytics repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=energy-grid-analytics&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
