import unittest
from datetime import datetime, timezone, timedelta
from energy_grid_analytics.models import MeterReading
from energy_grid_analytics import aggregation as agg
from energy_grid_analytics import forecasting as fc
from energy_grid_analytics.simulation import generate_readings

def R(h,kw,meter="M1"):
    return MeterReading(meter,datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(hours=h),kw,kw)
ROWS=[R(h,float(h%5+1)) for h in range(48)]
class TestAggregation(unittest.TestCase):
    def test_total_energy(self): self.assertAlmostEqual(agg.total_energy([R(0,2),R(1,3)]),5)
    def test_peak(self): self.assertEqual(agg.peak_demand(ROWS)["power_kw"],5)
    def test_peak_empty(self): self.assertEqual(agg.peak_demand([])["power_kw"],0)
    def test_load_factor_range(self): self.assertTrue(0<agg.load_factor(ROWS)<=1)
    def test_summarize(self):
        s=agg.summarize(ROWS); self.assertEqual(s["count"],48); self.assertEqual(s["meters"],1)
    def test_summarize_empty(self): self.assertEqual(agg.summarize([])["count"],0)
    def test_by_day(self): self.assertEqual(len(agg.by_day(ROWS)),2)
    def test_by_month(self): self.assertIn("2026-01",agg.by_month(ROWS))
    def test_by_meter(self):
        rows=ROWS+[R(0,10,meter="M2")]; self.assertEqual(set(agg.by_meter(rows)),{"M1","M2"})
    def test_hourly_profile_24(self): self.assertEqual(len(agg.hourly_profile(ROWS)),24)
    def test_weekday_profile(self): self.assertEqual(len(agg.weekday_profile(ROWS)),7)
    def test_top_consumers(self):
        rows=[R(0,5,meter="A"),R(0,9,meter="B")]; self.assertEqual(agg.top_consumers(rows)[0]["meter_id"],"B")
    def test_losses(self):
        l=agg.losses(100,92); self.assertEqual(l["loss_kwh"],8); self.assertAlmostEqual(l["loss_pct"],8)
    def test_carbon(self): self.assertAlmostEqual(agg.carbon_emissions(100,0.5)["co2_kg"],50)
    def test_diversity(self): self.assertAlmostEqual(agg.diversity_factor([10,10],16),1.25)
class TestForecasting(unittest.TestCase):
    def test_moving_average(self): self.assertEqual(fc.moving_average_forecast([2,4],3,2),[3,3,3])
    def test_exponential_smoothing(self):
        out=fc.exponential_smoothing([10,20],0.5); self.assertEqual(out,[10,15])
    def test_exponential_bad_alpha(self):
        with self.assertRaises(ValueError): fc.exponential_smoothing([1],0)
    def test_trend_forecast(self):
        out=fc.trend_forecast([1,2,3,4],2); self.assertAlmostEqual(out[0],5); self.assertAlmostEqual(out[1],6)
    def test_seasonal_naive(self):
        vals=list(range(24)); self.assertEqual(fc.seasonal_naive(vals,3),[0,1,2])
    def test_holt(self): self.assertEqual(len(fc.holt_forecast([1,2,3,4,5],4)),4)
    def test_forecast_dispatch_and_bad(self):
        self.assertEqual(len(fc.forecast([1]*30,5,"trend")),5)
        with self.assertRaises(ValueError): fc.forecast([1],1,"nope")
    def test_forecast_readings(self):
        out=fc.forecast_readings(generate_readings(1,3),24); self.assertEqual(len(out),24); self.assertIn("timestamp",out[0])
    def test_evaluate_perfect(self):
        e=fc.evaluate([1,2],[1,2]); self.assertEqual(e["mae"],0); self.assertEqual(e["rmse"],0)
    def test_backtest(self):
        vals=[float(i%24) for i in range(96)]; res=fc.backtest(vals,"seasonal_naive",24)
        self.assertEqual(res["n"],24); self.assertAlmostEqual(res["mae"],0)
    def test_trend_info(self): self.assertAlmostEqual(fc.trend_info([1,2,3])["slope_per_step"],1)
if __name__=="__main__": unittest.main()
