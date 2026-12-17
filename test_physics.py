"""Model checks that can run independently of Streamlit."""

import unittest

import numpy as np

from physics import (
    APPLICATIONS, BASELINE, GASES, ISOLATED, MISSIONS, STORED, bench_charge,
    charge_plan, evaluate_mission, flight_commands, mission_design, preflight_faults,
    revised_mission, simulate,
)
from station_view import station_payload


class PhysicsTests(unittest.TestCase):
    def test_three_reference_designs_qualify(self):
        for target, mission in MISSIONS.items():
            with self.subTest(target=target):
                cfg = mission_design(BASELINE, mission)
                run = simulate(cfg)
                self.assertEqual(run["status"], "Completed")
                self.assertAlmostEqual(run["x"][-1] * 1000, mission["stroke"])
                self.assertTrue(all(row[1] for row in evaluate_mission(cfg, run, mission)))
                self.assertLess(run["balance_error"], 0.001)
                self.assertFalse(preflight_faults(cfg, mission))

    def test_overspeed_timeout_stall_and_no_start(self):
        mission = list(MISSIONS.values())[1]
        cfg = mission_design(BASELINE, mission)
        fast = dict(cfg, damping=15.0)
        run = simulate(fast)
        self.assertEqual(run["status"], "Completed")
        failures = {name for name, ok, *_ in evaluate_mission(fast, run, mission) if not ok}
        self.assertEqual(failures, {"Maximum terminal velocity", "Maximum peak velocity"})
        boom = list(MISSIONS.values())[2]
        late = dict(mission_design(BASELINE, boom), pressure=60, diameter=18, volume=10, damping=80.0)
        run = simulate(late)
        self.assertEqual(run["status"], "Time limit reached")
        self.assertGreater(run["progress"], 0)
        self.assertLess(run["progress"], 100)
        rows = {name: (ok, actual) for name, ok, actual, *_ in evaluate_mission(late, run, boom)}
        self.assertEqual(rows["Maximum deployment time"], (False, "8.000 s"))
        cfg = dict(BASELINE, pressure=150, diameter=20, damping=10.0)
        for load, status in ((5.0, "Completed"), (35.0, "Stalled"), (100.0, "Failed to start")):
            trial = simulate(dict(cfg, load=load))
            self.assertEqual(trial["status"], status)
            if status == "Stalled":
                self.assertTrue(0 < trial["progress"] < 100)
                self.assertEqual(trial["v"][-1], 0)

    def test_reservoir_equilibrium_and_lab_applications(self):
        for label, kind in APPLICATIONS:
            mission = next((m for m in MISSIONS.values() if m["kind"] == kind), None)
            cfg = dict(mission_design(BASELINE, mission) if mission else BASELINE,
                       supply=100, tank_volume=30, model=STORED)
            with self.subTest(application=label):
                isolated, plan = bench_charge(dict(cfg, model=ISOLATED))
                self.assertIsNone(plan)
                self.assertEqual(isolated["pressure"], cfg["pressure"])
                actual, plan = bench_charge(cfg)
                self.assertLess(plan["headroom"], 0)
                self.assertAlmostEqual(plan["remaining"], actual["pressure"])
                self.assertAlmostEqual(cfg["supply"] * cfg["tank_volume"],
                                       plan["remaining"] * cfg["tank_volume"] + actual["pressure"] * cfg["volume"])
                self.assertEqual(actual["pressure"], plan["pressure"])
                for setup, preparation in ((isolated, None), (actual, plan)):
                    run = simulate(setup)
                    payload = station_payload(setup, {"kind":kind}, run, run["status"],
                                              charged=True, replay=True, lab=True,
                                              preparation=preparation)
                    self.assertEqual(payload["kind"], kind)
                    self.assertEqual(payload["standalone"], kind == "standalone")
                    self.assertEqual(payload["supply_visible"], preparation is not None)
                    self.assertAlmostEqual(payload["frames"][0][2], setup["pressure"])
                    self.assertAlmostEqual(payload["frames"][-1][1], run["x"][-1]*1000)

    def test_stored_charge_reaches_setpoint_and_interlocks(self):
        cfg = dict(BASELINE, supply=800, tank_volume=90, model=STORED)
        actual, plan = bench_charge(cfg)
        self.assertEqual(actual["pressure"], cfg["pressure"])
        self.assertAlmostEqual(plan["remaining"], 800 - 250 * 40 / 90)
        mission = next(iter(MISSIONS.values()))
        out_of_bounds = dict(cfg, supply=100, pressure=550, volume=120)
        self.assertEqual(len(preflight_faults(out_of_bounds,mission)), 3)
        self.assertLess(charge_plan(out_of_bounds)["headroom"], 0)
        self.assertFalse(flight_commands(2, 0, True, False))
        self.assertEqual(flight_commands(2, 1, True, False), {"isolation":(2, 0)})
        self.assertEqual(flight_commands(2, 1, False, False)["fill"], (2, 2))
        self.assertEqual(flight_commands(2, 2, False, False), {"isolation":(2, 3)})
        self.assertFalse(flight_commands(2, 3, False, False))
        self.assertEqual(flight_commands(2, 3, False, True), {"latch":(3, 4)})
        self.assertEqual(flight_commands(3, 3, False, True), {"latch":(3, 4)})
        self.assertFalse(flight_commands(3, 4, False, True))

    def test_revision_preserves_flight_hardware_and_sources(self):
        original = mission_design(BASELINE, next(iter(MISSIONS.values())))
        trial = dict(original, model=STORED, pressure=225, supply=850, tank_volume=50,
                     external=120, load=25., mass=3., stroke=200)
        revised = revised_mission(original, trial)
        for field in ("tank_volume", "external", "load", "mass", "stroke"):
            self.assertEqual(revised[field], original[field])
        self.assertEqual(revised["pressure"], trial["pressure"])
        self.assertEqual(revised["supply"], trial["supply"])
        self.assertEqual(revised_mission(original, dict(trial, model=ISOLATED))["supply"],
                         original["supply"])
        self.assertEqual(original["pressure"], 180)
        self.assertEqual(trial["tank_volume"], 50)

    def test_thermal_and_mechanical_identities(self):
        for gas in GASES:
            for process in ("Isothermal", "Polytropic", "Isentropic"):
                with self.subTest(gas=gas, process=process):
                    cfg = dict(BASELINE, gas=gas, process=process, external=18.0)
                    run = simulate(cfg)
                    pressure, volume = run["P"], run["V"]
                    ratio = volume / volume[0]
                    np.testing.assert_allclose(pressure * ratio**run["n"], pressure[0])
                    np.testing.assert_allclose(run["T"], cfg["temperature"] * ratio**(1-run["n"]))
                    np.testing.assert_allclose(run["Q"] - run["Wb"], run["dU"], atol=1e-12)
                    if process == "Isentropic":
                        np.testing.assert_allclose(run["Q"], 0, atol=1e-12)
                    np.testing.assert_allclose(run["Fgas"], (pressure-18000) * run["area"])
                    self.assertLess(run["balance_error"], 0.01)

    def test_stiff_edge_of_sandbox(self):
        cfg = dict(BASELINE, pressure=800, volume=5, temperature=200, diameter=50,
                   stroke=250, mass=.2, friction=40., load=0., damping=0., external=100.)
        run = simulate(cfg)
        self.assertTrue(np.isfinite(run["x"]).all())
        self.assertGreater(run["progress"], 0)
        self.assertLess(run["balance_error"], .25)
        self.assertLess(run["dt"], .002)
        fine = simulate(cfg, refinement=2)
        self.assertAlmostEqual(run["progress"], fine["progress"], delta=.03)


if __name__ == "__main__":
    unittest.main(verbosity=2)
