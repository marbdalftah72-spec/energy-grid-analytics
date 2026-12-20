import unittest
from datetime import datetime, timezone, timedelta
from energy_grid_analytics.models import MeterReading
from energy_grid_analytics.ingestion import parse_csv_text, parse_json_text, parse_jsonl_text, ingest, readings_to_csv, readings_to_json
from energy_grid_analytics.cleaning import dedupe, detect_gaps, fill_gaps, resample_hourly, rolling_mean, drop_bad, clip_outliers

CSV="meter_id,timestamp,energy_kwh,power_kw\nM1,2026-01-01T00:00:00Z,2,2\nM1,2026-01-01T01:00:00Z,3,3\n"
def R(h,kw=2.0,meter="M1",**kw2):
    return MeterReading(meter_id=meter,timestamp=datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(hours=h),energy_kwh=kw,power_kw=kw,**kw2)
class TestIngestion(unittest.TestCase):
    def test_parse_csv(self): self.assertEqual(len(parse_csv_text(CSV)),2)
    def test_parse_csv_aliases(self):
        rows=parse_csv_text("meter,time,kwh,kw\nM1,2026-01-01T00:00:00Z,2,2\n")
        self.assertEqual(rows[0].energy_kwh,2.0)
    def test_parse_json_list(self):
        rows=parse_json_text('[{"meter_id":"M1","timestamp":"2026-01-01T00:00:00Z","energy_kwh":1}]')
        self.assertEqual(len(rows),1)
    def test_parse_json_wrapped(self):
        rows=parse_json_text('{"readings":[{"meter_id":"M1","timestamp":"2026-01-01T00:00:00Z","energy_kwh":1}]}')
        self.assertEqual(len(rows),1)
    def test_parse_jsonl(self):
        rows=parse_jsonl_text('{"meter_id":"M1","timestamp":"2026-01-01T00:00:00Z","energy_kwh":1}\n{"meter_id":"M1","timestamp":"2026-01-01T01:00:00Z","energy_kwh":2}')
        self.assertEqual(len(rows),2)
    def test_ingest_rejects_bad(self):
        res=ingest([R(0),R(1,kw=-1)]); self.assertEqual(res["accepted_count"],1); self.assertEqual(res["rejected_count"],1)
    def test_export_csv_roundtrip(self):
        rows=parse_csv_text(readings_to_csv([R(0),R(1)])); self.assertEqual(len(rows),2)
    def test_export_json(self): self.assertIn("M1",readings_to_json([R(0)]))
class TestCleaning(unittest.TestCase):
    def test_dedupe(self): self.assertEqual(len(dedupe([R(0),R(0),R(1)])),2)
    def test_detect_gaps(self):
        gaps=detect_gaps([R(0),R(3)]); self.assertEqual(gaps[0]["missing_intervals"],2)
    def test_no_gaps(self): self.assertEqual(detect_gaps([R(0),R(1),R(2)]),[])
    def test_fill_gaps(self):
        filled=fill_gaps([R(0,kw=0),R(2,kw=4)]); self.assertEqual(len(filled),3)
        self.assertAlmostEqual(filled[1].power_kw,2.0); self.assertEqual(filled[1].quality.value,"estimated")
    def test_resample_hourly(self):
        rows=[MeterReading("M1",datetime(2026,1,1,0,15,tzinfo=timezone.utc),1,2),
              MeterReading("M1",datetime(2026,1,1,0,45,tzinfo=timezone.utc),1,4)]
        out=resample_hourly(rows); self.assertEqual(len(out),1); self.assertEqual(out[0].energy_kwh,2)
    def test_rolling_mean(self): self.assertEqual(rolling_mean([1,2,3],2),[1,1.5,2.5])
    def test_drop_bad(self): self.assertEqual(len(drop_bad([R(0),R(1,quality="bad")])),1)
    def test_clip_outliers(self):
        rows=[R(i,kw=2.0) for i in range(20)]+[R(21,kw=1000.0)]
        clipped=clip_outliers(rows); self.assertLess(max(r.power_kw for r in clipped),1000)
if __name__=="__main__": unittest.main()
