"""T2 regression: forecasts and policy simulation share the actual cutoff state."""

import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from policy_v2 import initial_state,simulate
from propulsion_durability.data import generate_unit,observe
from propulsion_durability.models import fit,calibrate,predict


class PolicyContinuityTests(unittest.TestCase):
    def test_initial_state_is_cutoff_history_and_all_policies_share_it(self):
        unit=generate_unit(301,"evaluation","hot")
        model=calibrate(fit([generate_unit(100+i,"train") for i in range(12)]),[generate_unit(200+i,"calibration") for i in range(20)])
        health=predict(model,observe(unit,1800),"hybrid")
        d,t,rate=initial_state(unit)
        self.assertEqual(t,next(s["true_temperature_K"] for s in unit["samples"] if s["time_s"]==1800))
        self.assertAlmostEqual((1.0-health["health_proxy"]),d,delta=.04)
        for policy in ("static","point","interval"):
            r=simulate(unit,model,health,policy,"linear",1.)
            self.assertEqual((r["initial_proxy"],r["initial_temperature_K"],r["true_unit_rate_s_inv"]),(d,t,rate))

    def test_latent_state_does_not_enter_policy_observation(self):
        v=observe(generate_unit(301,"evaluation"),1800)
        for key in ("event","rate","true_unit_rate_s_inv","initial_proxy"):
            self.assertNotIn(key,v)
        self.assertTrue(all("true_temperature_K" not in s for s in v["samples"]))
