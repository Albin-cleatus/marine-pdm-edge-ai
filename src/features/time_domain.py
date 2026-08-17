import numpy as np

def extract_time_domain_features(signal, eps=1e-12):
    signal = np.asarray(signal, dtype=np.float64)
    rms_val = np.sqrt(np.mean(signal**2))
    peak_val = np.max(np.abs(signal))
    return {
        "mean": float(np.mean(signal)),
        "rms": float(rms_val),
        "peak": float(peak_val),
        "crest_factor": float(peak_val / (rms_val + eps))
    }
