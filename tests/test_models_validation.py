import unittest
from datetime import datetime, timezone
from energy_grid_analytics.models import MeterReading, GridNode, TariffPlan, NodeType, Substation, Feeder
from energy_grid_analytics.validation import validate_reading, validate_node, validate_tariff, validate_batch, quality_score, ValidationError, assert_valid_reading
from energy_grid_analytics.config import GridConfig

def R(**kw):
    base=dict(meter_id="M1",timestamp=datetime(2026,1,1,tzinfo=timezone.utc),energy_kwh=2.0,power_kw=2.0)
    base.update(kw); return MeterReading(**base)

class TestModels(unittest.TestCase):
    def test_reading_defaults(self):
        r=R(); self.assertEqual(r.node_id,"M1"); self.assertTrue(r.is_valid_quality)
    def test_reading_from_dict_iso_z(self):
        r=MeterReading.from_dict({"meter_id":"M9","timestamp":"2026-01-01T00:00:00Z","energy_kwh":1})
        self.assertEqual(r.meter_id,"M9"); self.assertIsNotNone(r.timestamp.tzinfo)
    def test_reading_roundtrip(self):
        r=R(); r2=MeterReading.from_dict(r.to_dict()); self.assertEqual(r2.energy_kwh,r.energy_kwh)
    def test_apparent_power(self): self.assertAlmostEqual(R(power_kw=9.5,power_factor=0.95).apparent_power_kva,10.0)
    def test_node_type_coercion(self):
        n=GridNode("N1","Node","feeder"); self.assertEqual(n.node_type,NodeType.FEEDER)
    def test_substation_capacity_kw(self): self.assertEqual(Substation("S1","Sub",capacity_mva=10).capacity_kw,10000)
    def test_feeder_utilization(self): self.assertAlmostEqual(Feeder("F1","F",capacity_kw=200).utilization(50),0.25)
    def test_tariff_rate_for_hour(self):
        t=TariffPlan("t","T",peak_rate_per_kwh=0.4,offpeak_rate_per_kwh=0.1,peak_hours=(18,))
        self.assertEqual(t.rate_for_hour(18),0.4); self.assertEqual(t.rate_for_hour(3),0.1)
    def test_tariff_roundtrip(self):
        t=TariffPlan("t","T",peak_hours=(17,18)); self.assertEqual(TariffPlan.from_dict(t.to_dict()).peak_hours,(17,18))

class TestValidation(unittest.TestCase):
    def test_valid_reading(self): self.assertEqual(validate_reading(R()),[])
    def test_negative_energy(self): self.assertTrue(any("energy" in e for e in validate_reading(R(energy_kwh=-1))))
    def test_bad_power_factor(self): self.assertTrue(validate_reading(R(power_factor=2)))
    def test_bad_frequency(self): self.assertTrue(validate_reading(R(frequency_hz=10)))
    def test_missing_meter(self): self.assertTrue(validate_reading(R(meter_id="")))
    def test_assert_raises(self):
        with self.assertRaises(ValidationError): assert_valid_reading(R(energy_kwh=-5))
    def test_validate_node_self_parent(self):
        self.assertTrue(validate_node(GridNode("N1","x",parent_id="N1")))
    def test_validate_node_bad_lat(self):
        self.assertTrue(validate_node(GridNode("N1","x",latitude=999)))
    def test_validate_tariff_bad_tax(self):
        self.assertTrue(validate_tariff(TariffPlan("t","T",tax_rate=2)))
    def test_validate_tariff_tier_order(self):
        self.assertTrue(validate_tariff(TariffPlan("t","T",tiers=[(100,0.1),(50,0.2)])))
    def test_validate_batch_duplicates(self):
        valid,invalid=validate_batch([R(),R()]); self.assertEqual(len(valid),1); self.assertEqual(len(invalid),1)
    def test_quality_score(self):
        self.assertEqual(quality_score([R(),R(quality="estimated")]),0.75)
        self.assertEqual(quality_score([]),0.0)
    def test_config_validate(self):
        self.assertEqual(GridConfig().validate(),[])
        self.assertTrue(GridConfig(nominal_voltage_v=-1).validate())
if __name__=="__main__": unittest.main()
