"""Time-domain vibration features."""
import numpy as np


def extract_time_domain_features(signal, eps=1e-12):
    """Extract four features; eps is retained for API compatibility.

    Crest factor uses the exact dimensionless peak/RMS definition for any
    nonzero signal. The zero signal is assigned a crest factor of zero.
    """
    signal = np.asarray(signal, dtype=np.float64)
    if signal.ndim != 1 or signal.size == 0 or not np.all(np.isfinite(signal)):
        raise ValueError("Expected a nonempty finite one-dimensional signal.")
    if not np.isfinite(eps) or eps <= 0:
        raise ValueError("eps must be finite and positive.")
    # Normalize before squaring or averaging: finite samples can otherwise
    # overflow (or underflow) before the reduction is complete.
    peak_val = np.max(np.abs(signal))
    if peak_val == 0:
        return {"mean": 0.0, "rms": 0.0, "peak": 0.0, "crest_factor": 0.0}
    normalized = signal / peak_val
    normalized_rms = np.sqrt(np.mean(normalized**2))
    rms_val = peak_val * normalized_rms
    return {
        "mean": float(peak_val * np.mean(normalized)),
        "rms": float(rms_val),
        "peak": float(peak_val),
        "crest_factor": float(1.0 / normalized_rms),
    }
