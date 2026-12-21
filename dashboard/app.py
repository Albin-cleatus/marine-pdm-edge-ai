"""Run synthetic or file-backed vibration telemetry with python -m dashboard.app."""
import argparse
import csv
import json
from math import isfinite
from src.features.pipeline import MarineSignalGenerator
from src.features.frequency_domain import extract_frequency_features
from src.features.time_domain import extract_time_domain_features
from src.uplink_sim.uplink_sim import SatelliteUplinkChannel


def read_vibration_csv(path):
    """Read a single-column, headered vibration CSV with finite numeric values."""
    with open(path, newline="", encoding="utf-8-sig") as handle:
        rows = csv.reader(handle, strict=True)
        if next(rows, None) != ["vib_x"]:
            raise ValueError("Expected a single-column CSV with header vib_x.")
        samples = []
        for row in rows:
            try:
                if len(row) != 1:
                    raise ValueError("expected one vibration value")
                sample = float(row[0])
                if not isfinite(sample):
                    raise ValueError("expected a finite vibration value")
                samples.append(sample)
            except ValueError as exc:
                raise ValueError(f"Invalid vibration value on CSV line {rows.line_num}.") from exc
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--seed", type=int, default=42, help="synthetic random seed (default: 42)")
    source.add_argument("--csv", metavar="PATH", help="read a user-provided vibration CSV")
    parser.add_argument("--spectrum", action="store_true", help="include dominant AC spectral bin")
    parser.add_argument("--sample-rate", type=float, metavar="HZ",
                        help="uniform sampling rate for CSV spectrum analysis")
    parser.add_argument("--window-samples", type=int, metavar="N",
                        help="emit a diagnostic record for each complete N-sample CSV window")
    parser.add_argument("--hop-samples", type=int, metavar="N",
                        help="number of samples between CSV windows (default: window size)")
    args = parser.parse_args()
    if args.spectrum and args.csv and args.sample_rate is None:
        parser.error("--spectrum with --csv requires --sample-rate HZ.")
    if args.sample_rate is not None and not (args.csv and args.spectrum):
        parser.error("--sample-rate requires --csv and --spectrum.")
    if args.window_samples is not None:
        if not args.csv:
            parser.error("--window-samples requires --csv.")
        minimum = 4 if args.spectrum else 1
        if args.window_samples < minimum:
            parser.error(f"--window-samples must be at least {minimum}.")
        hop = args.window_samples if args.hop_samples is None else args.hop_samples
        if not 1 <= hop <= args.window_samples:
            parser.error("--hop-samples must be between 1 and the window size.")
    elif args.hop_samples is not None:
        parser.error("--hop-samples requires --window-samples.")
    uplink = SatelliteUplinkChannel()
    try:
        if args.csv:
            samples = read_vibration_csv(args.csv)
            if args.window_samples is not None:
                width = args.window_samples
                if len(samples) < width:
                    raise ValueError(f"CSV contains {len(samples)} samples, fewer than requested window size {width}.")
                # Yield one complete window at a time, with explicit source indices.
                scenarios = (("csv_input", samples[start:start + width], {
                    "start_sample": start,
                    "sample_count": width,
                    "hop_samples": hop,
                    "record_samples": len(samples),
                }) for start in range(0, len(samples) - width + 1, hop))
            else:
                scenarios = [("csv_input", samples, None)]
            sampling_rate = args.sample_rate
        else:
            generator = MarineSignalGenerator(seed=args.seed)
            sampling_rate = generator.fs
            scenarios = [(fault, generator.generate_sample(fault)["vib_x"], None)
                         for fault in ("normal", "imbalance")]
        for scenario, window_samples, window_info in scenarios:
            features = extract_time_domain_features(window_samples)
            frame = {"scenario": scenario, "features": features}
            if window_info is not None:
                frame["window"] = window_info
            if args.spectrum:
                frame["spectrum"] = extract_frequency_features(window_samples, sampling_rate)
            print(json.dumps(uplink.transmit(frame), allow_nan=False))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
