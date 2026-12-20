"""Compile and cross-check the ESP32 streaming features on a host C++ compiler."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.time_domain import extract_time_domain_features


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default="g++")
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        executable = Path(temp) / "features_host"
        if sys.platform == "win32":
            executable = executable.with_suffix(".exe")
        subprocess.run([args.compiler, "-std=c++11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-I", str(ROOT / "firmware/esp32_wokwi"),
                        str(ROOT / "tests/cpp/features_host.cpp"), "-o", str(executable)],
                       check=True, timeout=30)
        phase = 2 * np.pi * 25 * np.arange(400) / 1000
        vectors = {
            "zero": np.zeros(8), "alternating": np.array([1., -1., 1., -1.]),
            "impulse": np.array([0., 0., 4., 0.]), "normal_tone": 0.1 * np.sin(phase),
            "imbalance_tone": 1.9 * np.sin(phase),
            "random": np.random.default_rng(7).normal(size=1024),
            "tiny": np.array([1e-200, -1e-200, 0]), "large": np.array([1e200, 0, -1e200]),
            "extreme": np.array([np.finfo(float).max, np.finfo(float).max]),
        }
        for name, samples in vectors.items():
            result = subprocess.run([str(executable)], input="\n".join(map(str, samples)),
                                    check=True, text=True, capture_output=True, timeout=10)
            actual = json.loads(result.stdout)
            expected = extract_time_domain_features(samples)
            for feature, reference in expected.items():
                # The mean of an alternating/sinusoidal vector may cancel to
                # different residuals because streaming and NumPy sum in a
                # different order. Scale that tolerance by peak amplitude.
                atol = 1e-13 * expected["peak"] if feature == "mean" else 0.0
                np.testing.assert_allclose(actual[feature], reference, rtol=1e-12, atol=atol,
                                           err_msg=f"{name}: {feature}")
            print(f"{name}: C++ and NumPy features agree")
        print(f"Verified {len(vectors)} vectors; empty/nonfinite/reset checks passed in C++.")


if __name__ == "__main__":
    main()
