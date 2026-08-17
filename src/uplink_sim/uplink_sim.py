class SatelliteUplinkChannel:
    def transmit(self, frame):
        return {"status": "DELIVERED", "latency_sec": 0.81, "frame": frame}
