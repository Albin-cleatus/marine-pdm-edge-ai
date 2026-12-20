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

    def test_telemetry_cli_contract(self):
        import json
        import subprocess
        import sys

        command = [sys.executable, "-m", "dashboard.app", "--seed", "42"]
        first = subprocess.check_output(command, text=True, timeout=30)
        second = subprocess.check_output(command, text=True, timeout=30)
        self.assertEqual(first, second)
        records = [json.loads(line) for line in first.splitlines()]
        self.assertEqual([r["frame"]["scenario"] for r in records],
                         ["normal", "imbalance"])
        for record in records:
            self.assertEqual(record["status"], "DELIVERED")
            self.assertAlmostEqual(record["latency_sec"], 0.81)
            features = record["frame"]["features"]
            self.assertEqual(set(features), {"mean", "rms", "peak", "crest_factor"})
            self.assertTrue(all(np.isfinite(v) for v in features.values()))
        self.assertGreater(records[1]["frame"]["features"]["rms"],
                           records[0]["frame"]["features"]["rms"])

    def test_generator_validation(self):
        for options in ({"sampling_rate": 0}, {"base_rpm": -1}, {"sampling_rate": 10, "base_rpm": 600}):
            with self.assertRaises(ValueError):
                MarineSignalGenerator(**options)
        gen = MarineSignalGenerator(seed=1)
        for scenario, duration in (("unknown", 1), ("normal", 0), ("normal", float("nan"))):
            with self.assertRaises(ValueError):
                gen.generate_sample(scenario, duration)

    def test_zero_signal_features(self):
        self.assertEqual(extract_time_domain_features(np.zeros(8)), {"mean": 0.0, "rms": 0.0, "peak": 0.0, "crest_factor": 0.0})

    def test_extreme_finite_features(self):
        for amplitude in (1e-200, 1e200, np.finfo(np.float64).max):
            with self.subTest(amplitude=amplitude), np.errstate(over="raise", invalid="raise"):
                f = extract_time_domain_features([amplitude, amplitude])
                self.assertEqual(f["mean"], amplitude)
                self.assertEqual(f["rms"], amplitude)
                self.assertEqual(f["peak"], amplitude)
                self.assertTrue(np.isfinite(f["crest_factor"]))

    def test_csv_cli_contract(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            path = Path(directory) / "vibration.csv"
            command = [sys.executable, "-m", "dashboard.app", "--csv", str(path)]
            path.write_text("vib_x\n-1\n1\n", encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=True)
            frame = json.loads(result.stdout)["frame"]
            self.assertEqual(frame["scenario"], "csv_input")
            self.assertEqual(frame["features"]["mean"], 0)
            self.assertEqual(frame["features"]["rms"], 1)
            self.assertEqual(frame["features"]["peak"], 1)
            for invalid in ("vib_x\n", "wrong\n1\n", "vib_x\nNaN\n",
                            "vib_x\n1,2\n", "vib_x\ninvalid\n"):
                with self.subTest(invalid=invalid):
                    path.write_text(invalid, encoding="utf-8")
                    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("error:", result.stderr)
