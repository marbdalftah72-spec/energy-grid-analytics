# API reference

`EnergyGridService`: add_readings, load_file, add_node(s), add_tariff, seed_demo, readings_for, summary, hourly_profile, top_consumers, quality, forecast, backtest, anomalies, loading, run_alert_rules, list_alerts, acknowledge_alert, bill, bill_by_meter, compare_plans, report, health. `dispatch(service, action, params)` returns `{ok, action, result}` or `{ok: False, error}`; unknown actions list valid ones.
