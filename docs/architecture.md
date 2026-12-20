# Architecture

Layers: models/validation/config (domain) -> ingestion/cleaning (data quality) -> aggregation/forecasting/anomaly/capacity/billing (analytics) -> alerts/reporting/persistence (outputs) -> api facade + cli (interfaces). All stdlib; SQLite via `sqlite3`. The service facade is stateful and in-process; `dispatch()` provides an API-like dict router that a web layer could wrap without changing analytics code.

Data flow: file -> parse -> validate batch -> dedupe -> store (memory + SQLite) -> KPI/forecast/bill/alert queries -> report rendering.
