import unittest
import numpy as np
from dashboard.app import read_vibration_csv
from src.features.pipeline import MarineSignalGenerator
from src.features.frequency_domain import extract_frequency_features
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

    def test_crest_factor_scale_invariance(self):
        for scale in (1e-200, 1.0, 1e200):
            with self.subTest(scale=scale):
                features = extract_time_domain_features([scale, 0, -scale, 0])
                self.assertAlmostEqual(features["crest_factor"], np.sqrt(2))

    def test_complex_samples_rejected_before_cast(self):
        for samples in (np.array([1 + 2j] * 4), [1 + 0j] * 4,
                        np.array([np.complex128(1 + 2j)] * 4, dtype=object)):
            with self.subTest(dtype=np.asarray(samples).dtype):
                with self.assertRaisesRegex(ValueError, "real-valued"):
                    extract_time_domain_features(samples)
                with self.assertRaisesRegex(ValueError, "real-valued"):
                    extract_frequency_features(samples, 100)

    def test_frequency_estimation(self):
        fs, n, frequency = 1024, 1024, 32
        phase = 2 * np.pi * frequency * np.arange(n) / fs
        for scale in (1e-200, 1.0, 1e200):
            with self.subTest(scale=scale):
                features = extract_frequency_features(scale * (2 + np.sin(phase)), fs)
                self.assertEqual(features["dominant_frequency_hz"], frequency)
                self.assertEqual(features["bin_spacing_hz"], 1)
                self.assertEqual(features["sample_count"], n)
                self.assertTrue(0.6 < features["peak_bin_power_fraction"] < 0.8)
        features = extract_frequency_features(np.ones(n), fs)
        self.assertIsNone(features["dominant_frequency_hz"])
        self.assertEqual(features["peak_bin_power_fraction"], 0)
        nyquist = extract_frequency_features([-1, 1, -1, 1], 100)
        self.assertEqual(nyquist["dominant_frequency_hz"], 50)
        self.assertAlmostEqual(nyquist["peak_bin_power_fraction"], 2 / 3)
        for samples, rate in (([0, 1], fs), ([0, 1, 2, np.nan], fs),
                              (np.ones(n), 0), (np.ones(n), float("inf"))):
            with self.assertRaises(ValueError):
                extract_frequency_features(samples, rate)

    def test_spectrum_cli_contract(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        command = [sys.executable, "-m", "dashboard.app", "--spectrum"]
        records = [json.loads(line) for line in subprocess.check_output(
            command, text=True, timeout=30).splitlines()]
        for record in records:
            spectrum = record["frame"]["spectrum"]
            self.assertEqual(spectrum["sample_rate_hz"], 12000)
            self.assertLessEqual(abs(spectrum["dominant_frequency_hz"] - 29.5), 1)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "signal.csv"
            path.write_text("vib_x\n-1\n1\n-1\n1\n", encoding="utf-8")
            result = subprocess.run(command + ["--csv", str(path)], text=True,
                                    capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 2)
            result = subprocess.check_output(command + ["--csv", str(path),
                                                         "--sample-rate", "100"],
                                             text=True, timeout=30)
            self.assertEqual(json.loads(result)["frame"]["spectrum"]["sample_rate_hz"], 100)

    def test_csv_reader_rejects_nonfinite_sample_with_line_number(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            path = Path(directory) / "vibration.csv"
            for value in ("NaN", "inf", "-inf", "1e309"):
                with self.subTest(value=value):
                    path.write_text(f"vib_x\n1\n{value}\n", encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "Invalid vibration value on CSV line 3"):
                        read_vibration_csv(path)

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

    def test_windowed_csv_diagnostics(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            path = Path(directory) / "vibration.csv"
            # Complete overlapping windows expose a transition hidden by the aggregate.
            samples = [-1, 1] * 2 + [-4, 4] * 3 + [-4]
            path.write_text("vib_x\n" + "\n".join(map(str, samples)) + "\n", encoding="utf-8")
            command = [sys.executable, "-m", "dashboard.app", "--csv", str(path)]
            options = ["--window-samples", "4", "--hop-samples", "2", "--spectrum", "--sample-rate", "100"]
            records = [json.loads(line)["frame"] for line in subprocess.check_output(
                command + options, text=True, timeout=30).splitlines()]
            self.assertEqual([frame["window"]["start_sample"] for frame in records], [0, 2, 4, 6])
            for frame in records:
                window = frame["window"]
                self.assertEqual(window["sample_count"], 4)
                self.assertEqual(window["hop_samples"], 2)
                self.assertEqual(window["record_samples"], 11)
                start = window["start_sample"]
                expected_rms = np.sqrt(np.mean(np.square(samples[start:start+4])))
                self.assertAlmostEqual(frame["features"]["rms"], expected_rms)
                self.assertEqual(frame["spectrum"]["dominant_frequency_hz"], 50)
            self.assertEqual(records[0]["features"]["rms"], 1)
            self.assertEqual(records[-1]["features"]["rms"], 4)
            for options in (["--hop-samples", "2"], ["--window-samples", "20"],
                            ["--window-samples", "0"], ["--window-samples", "4", "--hop-samples", "5"],
                            ["--window-samples", "3", "--spectrum", "--sample-rate", "100"]):
                result = subprocess.run(command + options, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
