"""T2 authored fixtures. Consequential causality, censoring and numeric checks."""

from copy import deepcopy
import math
import unittest
from propulsion_durability.data import generate_unit, observe, validate_history, thermal_step
from propulsion_durability.models import ARMS, fit, calibrate, predict
from propulsion_durability.policy import envelope, simulate_policy


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train=[generate_unit(i+100,"train") for i in range(12)]
        cls.cal=[generate_unit(i+200,"calibration") for i in range(20)]
        cls.model=calibrate(fit(cls.train),cls.cal)
        cls.unit=generate_unit(301,"evaluation","hot")

    def test_stops_remain_censored(self):
        u=generate_unit(300,"evaluation")
        self.assertEqual(u["event"]["censoring"],"right")
        u["event"]["censoring"]="none"
        with self.assertRaises(ValueError):validate_history(u)

    def test_future_event_and_samples_cannot_affect_prediction(self):
        future=deepcopy(self.unit)
        for s in future["samples"]:
            if s["time_s"]>600:s["vibration_m_s2"]*=100
        future["event"]["time_s"]+=9000
        for arm in ARMS:
            self.assertEqual(predict(self.model,observe(self.unit,600),arm),predict(self.model,observe(future,600),arm))
        self.assertNotIn("event",observe(self.unit,600))

    def test_complete_units_do_not_cross_fit_boundaries(self):
        with self.assertRaises(ValueError):fit([self.unit])
        bad=deepcopy(self.cal);bad[0]["unit_id"]=self.train[0]["unit_id"]
        with self.assertRaises(ValueError):calibrate(fit(self.train),bad)

    def test_censored_targets_never_enter_sequence(self):
        targets={r["unit_id"] for r in self.model["sequence_library"]}
        for u in self.train:
            if u["event"]["censoring"]=="right":self.assertNotIn(u["unit_id"],targets)
        self.assertGreater(self.model["censored_train_units"],0)

    def test_missing_sensor_and_unknown_state_abstain_for_all_arms(self):
        for fault in ("missing_vibration","unknown_maintenance","replaced_component","unknown_mechanism","ood_load"):
            for arm in ARMS:self.assertEqual(predict(self.model,observe(self.unit,600,fault),arm)["status"],"abstain")

    def test_unflagged_sensor_drift_is_stress_not_oracle_abstention(self):
        v=observe(self.unit,1800,"sensor_drift")
        self.assertEqual(predict(self.model,v,"hybrid")["status"],"predicted")
        self.assertNotEqual(predict(self.model,v,"hybrid")["rul_s"],predict(self.model,observe(self.unit,1800),"hybrid")["rul_s"])

    def test_nonfinite_and_future_observations_rejected(self):
        v=observe(self.unit,600);v["samples"][-1]["time_s"]=660
        self.assertEqual(predict(self.model,v,"hybrid")["status"],"abstain")
        v=observe(self.unit,600);v["samples"][-1]["vibration_m_s2"]=math.nan
        self.assertEqual(predict(self.model,v,"hybrid")["status"],"abstain")

    def test_clock_and_unit_mismatches_rejected(self):
        u=deepcopy(self.unit);u["units"]["power_W"]="kW"
        with self.assertRaises(ValueError):validate_history(u)
        u=deepcopy(self.unit);u["samples"][1]["time_s"]=0
        with self.assertRaises(ValueError):validate_history(u)

    def test_thermal_identity_and_equilibrium(self):
        temp,ledger=thermal_step(360,300,1)
        self.assertEqual(temp,360)
        self.assertAlmostEqual(ledger["stored_J"],ledger["loss_J"]-ledger["cooling_J"])
        coarse=300.;fine=300.
        for _ in range(60):coarse,_=thermal_step(coarse,300,.8,60)
        for _ in range(120):fine,_=thermal_step(fine,300,.8,30)
        self.assertLess(abs(coarse-fine),.001)

    def test_thermal_fit_recovers_authored_coefficient(self):
        self.assertAlmostEqual(self.model["thermal_cooling_W_K"],40,places=9)

    def test_intervals_have_declared_semantics_and_bounds(self):
        for arm in ARMS:
            p=predict(self.model,observe(self.unit,600),arm)
            self.assertGreaterEqual(p["interval_s"][0],0)
            self.assertLessEqual(p["interval_s"][0],p["rul_s"])
            self.assertGreaterEqual(p["interval_s"][1],p["rul_s"])

    def test_insufficient_calibration_fails_explicitly(self):
        with self.assertRaises(ValueError):calibrate(fit(self.train),self.cal[:2])

    def test_envelope_all_three_regions(self):
        p=predict(self.model,observe(self.unit,600),"hybrid")
        self.assertEqual(envelope(p,330,.8)["region"],"valid")
        self.assertEqual(envelope(p,395,.8)["region"],"invalid")
        self.assertEqual(envelope(p,330,1.7)["region"],"indeterminate")
        self.assertIsNone(envelope(p,330,.8,7200)["max_power_W"])

    def test_policies_match_demand_initial_health_and_honor_power(self):
        h=predict(self.model,observe(self.unit,1800),"hybrid")
        runs=[simulate_policy(self.unit,self.model,h,p) for p in ("static","point","interval")]
        self.assertEqual(len({r["demanded_J"] for r in runs}),1)
        self.assertEqual(len({r["initial_proxy"] for r in runs}),1)
        for r in runs:
            self.assertAlmostEqual(r["delivered_J"]+r["unmet_J"],r["demanded_J"])
            self.assertTrue(all(0<=s["delivered_W"]<=s["demand_W"] for s in r["trace"]))

    def test_unknown_labels_preserved(self):
        u=deepcopy(self.unit);u["event"].update(type="unknown",censoring="unknown")
        validate_history(u)
        self.assertEqual(observe(u,600),observe(self.unit,600))


if __name__=="__main__":unittest.main()
