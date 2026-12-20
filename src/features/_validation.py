"""Shared input contract for real-valued vibration samples."""
import numpy as np


def finite_real_signal(signal, minimum_samples):
    """Return a one-dimensional float64 array without silent complex casting."""
    values = np.asarray(signal)
    if np.iscomplexobj(values) or (values.dtype.kind == "O" and
                                   any(np.iscomplexobj(value) for value in values.flat)):
        raise ValueError("Vibration samples must be real-valued.")
    try:
        values = values.astype(np.float64, copy=False)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Vibration samples must contain numeric values.") from exc
    if (values.ndim != 1 or values.size < minimum_samples or
            not np.all(np.isfinite(values))):
        raise ValueError(f"Expected at least {minimum_samples} finite one-dimensional samples.")
    return values
