# CLI reference

`python -m energy_grid_analytics demo|summary|forecast|bill|alerts|anomalies|loading|health|generate|report`. Common flags: `--input FILE`, `--meters N`, `--days N`. Forecast: `--horizon`, `--method` (moving_average, exponential, trend, seasonal_naive, holt). Bill: `--rate`, `--fixed`. Generate: `--format csv|json`. Report: `--format text|markdown|html|json --output FILE --title TEXT`. Without `--input`, deterministic synthetic demo data is used.
