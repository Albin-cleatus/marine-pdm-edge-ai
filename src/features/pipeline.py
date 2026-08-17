import numpy as np

class MarineSignalGenerator:
    def __init__(self, sampling_rate=12000.0, base_rpm=1770.0):
        self.fs = sampling_rate
        self.fr = base_rpm / 60.0

    def generate_sample(self, fault_type, duration_sec=1.0):
        t = np.linspace(0, duration_sec, int(self.fs * duration_sec), endpoint=False)
        vib_x = np.random.normal(0, 0.05, len(t)) + 0.1 * np.sin(2 * np.pi * self.fr * t)
        if fault_type == "imbalance":
            vib_x += 1.8 * np.sin(2 * np.pi * self.fr * t)
        return {"vib_x": vib_x}
