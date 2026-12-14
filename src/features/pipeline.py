"""Synthetic single-axis marine vibration signal generator."""
import numpy as np


class MarineSignalGenerator:
    def __init__(self, sampling_rate=12000.0, base_rpm=1770.0, seed=None):
        if not np.isfinite(sampling_rate) or sampling_rate <= 0:
            raise ValueError("Sampling rate must be finite and positive.")
        if not np.isfinite(base_rpm) or not 0 < base_rpm / 60 < sampling_rate / 2:
            raise ValueError("Rotation frequency must be positive and below Nyquist.")
        self.fs = sampling_rate
        self.fr = base_rpm / 60.0
        self.rng = np.random.default_rng(seed)

    def generate_sample(self, fault_type, duration_sec=1.0):
        if fault_type not in ("normal", "imbalance"):
            raise ValueError("Supported fault types: normal, imbalance.")
        if not np.isfinite(duration_sec) or duration_sec <= 0:
            raise ValueError("Duration must be finite and positive.")
        n = int(self.fs * duration_sec)
        if n < 1:
            raise ValueError("Duration must contain at least one sample.")
        t = np.arange(n) / self.fs
        amplitude = 1.9 if fault_type == "imbalance" else 0.1
        vib_x = self.rng.normal(0, 0.05, n) + amplitude * np.sin(2 * np.pi * self.fr * t)
        return {"vib_x": vib_x}
