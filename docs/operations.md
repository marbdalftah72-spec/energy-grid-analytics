# Operations

Run tests: `python -m unittest discover -s tests -v`. Persistence: JSON snapshots or SQLite file via `EnergyGridService(db_path='grid.db')`. Thresholds via `GridConfig` (env prefix `GRID_`, e.g. `GRID_NOMINAL_VOLTAGE_V=400`). Retention helper: `GridDatabase.delete_readings_before(cutoff)`.
