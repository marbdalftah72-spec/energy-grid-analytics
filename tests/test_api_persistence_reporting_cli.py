import unittest, json, tempfile, os, io, contextlib
from energy_grid_analytics import EnergyGridService
from energy_grid_analytics.api import dispatch
from energy_grid_analytics.models import TariffPlan
from energy_grid_analytics.persistence import GridDatabase, save_readings_json, load_readings_json
from energy_grid_analytics.simulation import generate_readings, generate_network, solar_profile, battery_dispatch
from energy_grid_analytics.reporting import text_report, markdown_report, html_report, json_report
from energy_grid_analytics.cli import main as cli_main

class TestService(unittest.TestCase):
    def setUp(self):
        self.svc=EnergyGridService(); self.svc.seed_demo(meters=3,days=7)
    def tearDown(self): self.svc.close()
    def test_seed_and_summary(self):
        s=self.svc.summary(); self.assertEqual(s["count"],3*7*24); self.assertGreater(s["total_energy_kwh"],0)
    def test_health(self):
        h=self.svc.health(); self.assertEqual(h["status"],"ok"); self.assertGreater(h["nodes"],0)
    def test_forecast(self): self.assertEqual(len(self.svc.forecast(24)),24)
    def test_bill_default_and_tariff(self):
        self.assertGreater(self.svc.bill()["total"],0)
        self.svc.add_tariff(TariffPlan("x","X",base_rate_per_kwh=0.1))
        self.assertEqual(self.svc.bill(plan_id="x")["plan_id"],"x")
    def test_alerts_flow(self):
        self.svc.run_alert_rules(); self.assertIn("total",self.svc.alert_summary())
        self.assertIsInstance(self.svc.list_alerts(),list)
    def test_anomalies_keys(self):
        self.assertEqual(set(self.svc.anomalies()),{"zscore","iqr","sudden_changes","flatlines"})
    def test_loading(self): self.assertTrue(self.svc.loading())
    def test_reports_all_formats(self):
        for fmt in ("text","markdown","html","json"):
            self.assertTrue(self.svc.report(fmt=fmt))
        self.assertIn("#",self.svc.report(fmt="markdown"))
        self.assertIn("<html",self.svc.report(fmt="html"))
        json.loads(self.svc.report(fmt="json"))
    def test_dispatch_ok_and_unknown(self):
        self.assertTrue(dispatch(self.svc,"summary")["ok"])
        self.assertIn("error",dispatch(self.svc,"bogus"))
    def test_add_bad_readings_rejected(self):
        from energy_grid_analytics.models import MeterReading
        from datetime import datetime,timezone
        res=self.svc.add_readings([MeterReading("BAD",datetime(2026,2,1,tzinfo=timezone.utc),-1,-1)])
        self.assertEqual(res["rejected"],1)
    def test_quality_and_top(self):
        self.assertIn("quality_score",self.svc.quality()); self.assertTrue(self.svc.top_consumers(2))
class TestPersistenceSimulationReporting(unittest.TestCase):
    def test_sqlite_roundtrip(self):
        with GridDatabase(":memory:") as db:
            rows=generate_readings(2,2); self.assertEqual(db.insert_readings(rows),len(rows))
            self.assertEqual(len(db.query_readings(meter_id="METER-001")),48)
            self.assertGreater(db.total_energy(),0); self.assertEqual(db.counts()["readings"],len(rows))
    def test_json_persistence(self):
        rows=generate_readings(1,1)
        with tempfile.TemporaryDirectory() as d:
            p=os.path.join(d,"r.json"); save_readings_json(p,rows)
            self.assertEqual(len(load_readings_json(p)),len(rows))
    def test_simulation_deterministic(self):
        a=generate_readings(2,2,seed=7); b=generate_readings(2,2,seed=7)
        self.assertEqual([r.power_kw for r in a],[r.power_kw for r in b])
    def test_generate_network(self):
        nodes=generate_network(2,3,10); self.assertEqual(len(nodes),2+6+60)
    def test_solar_profile(self):
        p=solar_profile(); self.assertEqual(len(p),24); self.assertEqual(p[0],0); self.assertGreater(max(p),0)
    def test_battery_dispatch(self):
        out=battery_dispatch([1,5],[5,0],capacity_kwh=10)
        self.assertGreater(out[0]["charge_kw"],0); self.assertGreater(out[1]["discharge_kw"],0)
    def test_reporting_functions(self):
        rows=generate_readings(2,2)
        self.assertIn("Total energy",text_report(rows))
        self.assertIn("Hourly profile",markdown_report(rows))
        self.assertIn("<table",html_report(rows))
        self.assertIn("summary",json.loads(json_report(rows)))
class TestCLI(unittest.TestCase):
    def run_cli(self,argv):
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf): code=cli_main(argv)
        return code,buf.getvalue()
    def test_cli_demo(self):
        code,out=self.run_cli(["demo","--meters","2","--days","2"]); self.assertEqual(code,0); self.assertIn("Energy",out)
    def test_cli_summary_json(self):
        code,out=self.run_cli(["summary","--meters","2","--days","2"])
        self.assertEqual(code,0); self.assertTrue(json.loads(out)["ok"])
    def test_cli_generate_csv(self):
        code,out=self.run_cli(["generate","--meters","1","--days","1"])
        self.assertIn("meter_id",out)
    def test_cli_forecast_bill(self):
        self.assertEqual(self.run_cli(["forecast","--meters","1","--days","3"])[0],0)
        code,out=self.run_cli(["bill","--meters","1","--days","2"]); self.assertIn("total",json.loads(out))
if __name__=="__main__": unittest.main()
