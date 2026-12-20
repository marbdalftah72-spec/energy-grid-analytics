import unittest
from datetime import datetime, timezone, timedelta
from energy_grid_analytics.models import MeterReading, GridNode, NodeType, TariffPlan
from energy_grid_analytics import billing, capacity, anomaly
from energy_grid_analytics.alerts import AlertStore, evaluate_rules

def R(h,kw,meter="M1",**kw2):
    return MeterReading(meter,datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(hours=h),kw,kw,**kw2)
class TestBilling(unittest.TestCase):
    def test_flat_bill(self):
        b=billing.bill([R(0,10),R(1,10)],TariffPlan("f","Flat",base_rate_per_kwh=0.2,fixed_charge=5))
        self.assertEqual(b["energy_kwh"],20); self.assertEqual(b["total"],9.0)
    def test_tou_bill(self):
        plan=TariffPlan("t","TOU",peak_rate_per_kwh=0.4,offpeak_rate_per_kwh=0.1,peak_hours=(18,),fixed_charge=0)
        b=billing.bill([R(18,10),R(3,10)],plan); self.assertEqual(b["total"],5.0)
    def test_tiered(self):
        total,bd=billing.tiered_charge(150,[(100,0.1),(None,0.2)]); self.assertAlmostEqual(total,20)
    def test_tiered_bill(self):
        plan=TariffPlan("ti","Tier",fixed_charge=0,tiers=[(100,0.1),(None,0.2)])
        self.assertEqual(billing.bill([R(0,150)],plan)["total"],20.0)
    def test_demand_and_tax(self):
        plan=TariffPlan("d","D",base_rate_per_kwh=0,fixed_charge=0,demand_charge_per_kw=2,tax_rate=0.1)
        b=billing.bill([R(0,10)],plan); self.assertEqual(b["demand_charge"],20); self.assertEqual(b["total"],22.0)
    def test_bill_by_meter(self):
        out=billing.bill_by_meter([R(0,10,meter="A"),R(0,5,meter="B")],TariffPlan("f","F"))
        self.assertEqual(set(out),{"A","B"})
    def test_compare_plans_sorted(self):
        plans=[TariffPlan("a","A",base_rate_per_kwh=0.3),TariffPlan("b","B",base_rate_per_kwh=0.1)]
        self.assertEqual(billing.compare_plans([R(0,100)],plans)[0]["plan_id"],"b")
    def test_savings(self):
        s=billing.savings({"total":100},{"total":80}); self.assertEqual(s["savings"],20)
class TestCapacity(unittest.TestCase):
    def nodes(self):
        return [GridNode("S1","Sub",NodeType.SUBSTATION,"",1000,33),
                GridNode("F1","Feeder",NodeType.FEEDER,"S1",100,11),
                GridNode("M1","Meter",NodeType.METER,"F1",50,0.4)]
    def test_headroom_ok(self): self.assertEqual(capacity.headroom(50,100)["status"],"ok")
    def test_headroom_overload(self): self.assertEqual(capacity.headroom(120,100)["status"],"overloaded")
    def test_node_loading(self):
        rows=[MeterReading("M1",datetime(2026,1,1,tzinfo=timezone.utc),90,90,node_id="F1")]
        loading=capacity.node_loading(self.nodes(),rows)
        self.assertEqual(loading[0]["node_id"],"F1"); self.assertEqual(loading[0]["utilization_pct"],90)
    def test_overload_alerts(self):
        rows=[MeterReading("M1",datetime(2026,1,1,tzinfo=timezone.utc),120,120,node_id="F1")]
        alerts=capacity.overload_alerts(self.nodes(),rows); self.assertEqual(alerts[0].code,"OVERLOAD_CRITICAL")
    def test_descendants_ancestors(self):
        self.assertEqual(set(capacity.descendants(self.nodes(),"S1")),{"F1","M1"})
        self.assertEqual(capacity.ancestors(self.nodes(),"M1"),["F1","S1"])
    def test_topology_missing_parent(self):
        issues=capacity.topology_issues([GridNode("A","a",parent_id="ZZ")]); self.assertTrue(issues)
    def test_capacity_by_type(self): self.assertEqual(capacity.capacity_by_type(self.nodes())["feeder"],100)
    def test_hosting_and_n1(self):
        self.assertEqual(capacity.hosting_capacity(100,50,20)["available_kw"],30)
        self.assertFalse(capacity.n_minus_one(100,60,50)["secure"])
class TestAnomalyAlerts(unittest.TestCase):
    def test_zscore(self):
        rows=[R(i,2.0) for i in range(30)]+[R(31,50.0)]
        self.assertTrue(anomaly.zscore_anomalies(rows,threshold=3))
    def test_iqr(self):
        rows=[R(i,2.0) for i in range(20)]+[R(21,100.0)]; self.assertTrue(anomaly.iqr_outliers(rows))
    def test_sudden_change(self):
        self.assertTrue(anomaly.sudden_changes([R(0,1),R(1,10)]))
    def test_power_quality_voltage(self):
        alerts=anomaly.power_quality_alerts([R(0,2,voltage_v=150)])
        self.assertTrue(any(a.code=="VOLTAGE_OUT_OF_BAND" for a in alerts))
    def test_power_quality_pf_freq(self):
        codes={a.code for a in anomaly.power_quality_alerts([R(0,2,power_factor=0.5,frequency_hz=48)])}
        self.assertIn("LOW_POWER_FACTOR",codes); self.assertIn("FREQUENCY_DEVIATION",codes)
    def test_flatline(self):
        self.assertTrue(anomaly.flatline_detection([R(i,2.0) for i in range(8)],min_run=6))
    def test_alert_store(self):
        store=AlertStore(); found=evaluate_rules([R(0,2,voltage_v=150)])
        store.add_many(found); self.assertGreater(store.summary()["total"],0)
        aid=found[0].alert_id; self.assertTrue(store.acknowledge(aid))
        self.assertFalse(store.acknowledge("missing"))
if __name__=="__main__": unittest.main()
