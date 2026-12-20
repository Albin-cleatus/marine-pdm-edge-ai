# Marine-PdM: Edge-AI Predictive Maintenance for Marine Machinery

[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Python checks](https://github.com/Albin-cleatus/marine-pdm-edge-ai/actions/workflows/pylint.yml/badge.svg?branch=main)](https://github.com/Albin-cleatus/marine-pdm-edge-ai/actions/workflows/pylint.yml)

Early-stage software prototype for exploring vibration-based machinery monitoring and telemetry. The included demonstration uses synthetic data and accepts user-provided vibration samples for offline feature extraction. No measurements from a marine asset are included.

## Implemented

- Single-axis vibration simulation for normal and imbalance scenarios, with optional reproducible random seed.
- Mean, RMS, peak and crest-factor extraction.
- Mock satellite uplink returning a fixed latency and delivery status.
- Command-line telemetry demonstration emitting JSON records from synthetic vibration or a user-provided sample file.

```text
Synthetic vibration ─┐
Vibration CSV ────────┴─> time-domain features -> mock uplink -> JSON output
```

## Run locally

Python 3.11 or 3.12 is targeted by the CI configuration.

```bash
git clone https://github.com/Albin-cleatus/marine-pdm-edge-ai.git
cd marine-pdm-edge-ai
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m dashboard.app --seed 42
python -m unittest discover -s tests -v
```

On Windows PowerShell, activate using `.venv\Scripts\Activate.ps1`.

## Telemetry output

The command emits two newline-delimited JSON records, first `normal` and then `imbalance`. Each includes a mock `status` (`DELIVERED`), `latency_sec` (0.81), and a `frame` with the scenario name and four numerical features (`mean`, `rms`, `peak`, `crest_factor`). The imbalance scenario has a larger synthetic RMS; this is not a trained fault-classification result. Repeating the same seed within the same software environment reproduces the output. The regression suite exercises the actual command-line interface and validates this contract.

### Use your own samples

```bash
python -m dashboard.app --csv examples/vibration.csv
```

Provide a UTF-8 CSV with a single `vib_x` header and one finite numeric sample per row. The included four-sample fixture is a hand-authored example. Its mean is 0, RMS is 1, and peak magnitude is 1. The command emits one record with scenario `csv_input`; these values are in the units of the input samples. The file path and numeric values are validated before output. No classifier is run, and the link status and latency are still simulated.

```csv
vib_x
-1
1
-1
1
```

## Embedded simulation

[Wokwi ESP32 project](https://wokwi.com/projects/472601807374213121). The checked-in Arduino sketch currently initializes serial and waits; it is not a deployed diagnostic pipeline. The external simulation has not been verified in this maintenance pass.

## Repository layout

- `src/features/` — signal generator and feature extraction.
- `src/uplink_sim/` — mock satellite channel.
- `dashboard/app.py` — command-line telemetry demonstration.
- `firmware/esp32_wokwi/` — starter ESP32 sketch.
- `examples/` — small hand-authored input fixture.
- `tests/` — regression tests.

## Planned, not yet implemented

Multichannel sensor acquisition, motor current signature analysis, trained fault classifier, rate-limited satellite channel, STM32/FreeRTOS deployment, standards-based vibration severity and maintenance work orders.

This is an educational prototype, not a validated industrial diagnostic or safety system. Synthetic amplitudes and mock link latency do not represent measured shipboard performance.

## Maintenance and licensing

[Contributing](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Security reporting](SECURITY.md) · [MIT license](LICENSE) · [Provenance](NOTICE.md)

Original repository material is licensed under MIT; external dependencies retain their respective terms. The primary maintainer is Albin Cleatus. Report actual defects with reproducible evidence.
