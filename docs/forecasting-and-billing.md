# Forecasting and billing

Forecast methods: moving average, simple exponential smoothing, Holt linear trend, OLS trend, seasonal-naive (default, 24h season). `backtest` holds out the tail and reports MAE/RMSE/MAPE/bias. Billing supports flat, time-of-use (peak hours), progressive tiers, demand charge on peak kW, fixed charge and tax; `compare_plans` ranks plans by total; `savings` quantifies switching.
