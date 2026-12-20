"""Dominant AC frequency estimation for uniformly sampled vibration."""
import numpy as np


def extract_frequency_features(signal, sampling_rate):
    """Return peak-bin frequency and its share of windowed AC spectral power.

    Mean removal and a Hann window precede a one-sided FFT. Frequency
    resolution is fs/N, and no interpolation beyond the FFT grid is implied.
    DC is excluded; a constant signal has no dominant AC frequency.
    """
    signal = np.asarray(signal, dtype=np.float64)
    if signal.ndim != 1 or signal.size < 4 or not np.all(np.isfinite(signal)):
        raise ValueError("Spectrum requires at least four finite one-dimensional samples.")
    if not np.isfinite(sampling_rate) or sampling_rate <= 0:
        raise ValueError("Sampling rate must be finite and positive.")
    spacing = sampling_rate / signal.size
    if spacing == 0:
        raise ValueError("Sampling rate is too small to represent FFT bin spacing.")
    result = {
        "sample_rate_hz": float(sampling_rate),
        "sample_count": int(signal.size),
        "bin_spacing_hz": float(spacing),
        "dominant_frequency_hz": None,
        "peak_bin_power_fraction": 0.0,
    }
    if np.all(signal == signal[0]):
        return result
    # Normalize before subtraction and the FFT to prevent overflow when
    # finite vibration amplitudes approach the floating-point limits.
    normalized = signal / np.max(np.abs(signal))
    # Periodic Hann is appropriate for FFT blocks, including the Nyquist bin.
    windowed = (normalized - normalized.mean()) * np.hanning(signal.size + 1)[:-1]
    power = np.abs(np.fft.rfft(windowed))**2
    power[0] = 0
    # Account for negative-frequency partner bins in the one-sided spectrum.
    if signal.size % 2 == 0:
        power[1:-1] *= 2
    else:
        power[1:] *= 2
    total = power.sum()
    if total > 0:
        peak_bin = int(np.argmax(power))
        result["dominant_frequency_hz"] = float(peak_bin * spacing)
        result["peak_bin_power_fraction"] = float(power[peak_bin] / total)
    return result
