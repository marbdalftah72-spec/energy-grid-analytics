# Data formats

CSV header: `meter_id,timestamp,energy_kwh,power_kw,voltage_v,current_a,power_factor,frequency_hz,quality,node_id`. Timestamps are ISO-8601 (UTC `Z` accepted). Aliases accepted: meter/id, time/ts, kwh, kw, voltage, current, pf, freq. JSON: a list of reading objects or `{"readings": [...]}`. JSONL: one object per line. Quality values: good, estimated, suspect, bad, missing.
