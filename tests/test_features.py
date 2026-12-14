import unittest
import numpy as np
from src.features.pipeline import MarineSignalGenerator
from src.features.time_domain import extract_time_domain_features
from src.uplink_sim.uplink_sim import SatelliteUplinkChannel


class MarineTests(unittest.TestCase):
    def test_synthetic_imbalance(self):
        gen = MarineSignalGenerator(seed=42)
        normal = extract_time_domain_features(gen.generate_sample("normal")["vib_x"])
        fault = extract_time_domain_features(gen.generate_sample("imbalance")["vib_x"])
        self.assertGreater(fault["rms"], 5 * normal["rms"])

    def test_features(self):
        f = extract_time_domain_features([-1, 1])
        self.assertAlmostEqual(f["rms"], 1)
        self.assertAlmostEqual(f["crest_factor"], 1)
        for invalid in ([], [np.nan], [[1, 2]]):
            with self.assertRaises(ValueError):
                extract_time_domain_features(invalid)

    def test_seed_and_uplink(self):
        a = MarineSignalGenerator(seed=7).generate_sample("normal")["vib_x"]
        b = MarineSignalGenerator(seed=7).generate_sample("normal")["vib_x"]
        np.testing.assert_array_equal(a, b)
        self.assertEqual(SatelliteUplinkChannel().transmit({"x": 1})["frame"], {"x": 1})
