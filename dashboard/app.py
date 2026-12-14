"""Run a reproducible, synthetic telemetry example with python -m dashboard.app."""
import argparse
import json
from src.features.pipeline import MarineSignalGenerator
from src.features.time_domain import extract_time_domain_features
from src.uplink_sim.uplink_sim import SatelliteUplinkChannel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generator = MarineSignalGenerator(seed=args.seed)
    uplink = SatelliteUplinkChannel()
    for fault in ("normal", "imbalance"):
        data = generator.generate_sample(fault)
        features = extract_time_domain_features(data["vib_x"])
        print(json.dumps(uplink.transmit({"scenario": fault, "features": features})))


if __name__ == "__main__":
    main()
