"""
Module 1 Assignment — Task 1.1
MQTT Sensor Publisher  (COMPLETED)
"""

import json
import logging
import random
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional

import paho.mqtt.client as mqtt

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

BROKER_HOST = "localhost"
BROKER_PORT = 1883
CLIENT_ID   = "smartfactory-publisher-001"

LINES   = ["line1", "line2"]
SENSORS = {
    "temperature": {"unit": "C",    "base": 70.0, "noise": 3.0,  "qos": 1},
    "vibration":   {"unit": "mm/s", "base": 1.2,  "noise": 0.3,  "qos": 0},
    "power":       {"unit": "kW",   "base": 45.0, "noise": 5.0,  "qos": 2},
}

CRITICAL_TEMP_THRESHOLD = 85.0


@dataclass
class SensorReading:
    line:      str
    sensor:    str
    value:     float
    unit:      str
    timestamp: str
    seq:       int


class SmartFactoryPublisher:
    """Publishes simulated sensor data for the SmartFactory assignment."""

    def __init__(self, broker_host: str = BROKER_HOST, broker_port: int = BROKER_PORT):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self._seq: dict[str, int] = {}
        self._client: Optional[mqtt.Client] = None
        self._connected = False

    def _build_client(self) -> mqtt.Client:
        """
        Create MQTT client with persistent session (clean_session=False)
        and configure Last Will and Testament for factory/line1/status.
        """
        client = mqtt.Client(client_id=CLIENT_ID, clean_session=False)
        # LWT: if we crash, broker auto-publishes "offline" for us
        client.will_set(
            topic="factory/line1/status",
            payload="offline",
            qos=1,
            retain=True,
        )
        client.on_connect = self.on_connect
        client.on_publish  = self.on_publish
        return client

    def connect(self) -> None:
        """Connect to broker, start network loop, publish 'online' status."""
        self._client = self._build_client()
        self._client.connect(self.broker_host, self.broker_port, keepalive=60)
        # loop_start() runs network I/O in a background thread
        self._client.loop_start()
        time.sleep(1)  # wait for connection to establish
        # Announce each line is online (retained = new subscribers see it immediately)
        for line in LINES:
            self._client.publish(
                f"factory/{line}/status",
                "online",
                qos=1,
                retain=True,
            )
        log.info("Published 'online' retained status for all lines")

    def disconnect(self) -> None:
        """Cleanly disconnect: publish 'offline' retained for each line, then stop."""
        if self._client is None:
            return
        for line in LINES:
            self._client.publish(f"factory/{line}/status", "offline", qos=1, retain=True)
        self._client.loop_stop()
        self._client.disconnect()
        log.info("Disconnected cleanly")

    def on_connect(self, client, userdata, flags, rc: int) -> None:
        """Called when connection is established (or fails)."""
        if rc == 0:
            log.info("Connected (rc=0)")
            self._connected = True
        else:
            log.error(f"Connection refused: {rc}")

    def on_publish(self, client, userdata, mid: int) -> None:
        """Called when broker confirms receipt (PUBACK)."""
        log.debug(f"PUBACK received for mid={mid}")

    def _simulate_reading(self, line: str, sensor: str) -> SensorReading:
        """Generate a realistic simulated sensor reading with Gaussian noise."""
        cfg   = SENSORS[sensor]
        value = round(cfg["base"] + random.gauss(0, cfg["noise"]), 3)
        key   = f"{line}/{sensor}"
        self._seq[key] = self._seq.get(key, 0) + 1
        return SensorReading(
            line=line,
            sensor=sensor,
            value=value,
            unit=cfg["unit"],
            timestamp=datetime.now(timezone.utc).isoformat(),
            seq=self._seq[key],
        )

    def _topic(self, line: str, sensor: str) -> str:
        """Return topic string: factory/{line}/{sensor}"""
        return f"factory/{line}/{sensor}"

    def publish_reading(self, line: str, sensor: str) -> SensorReading:
        """Simulate a reading, publish it at the correct QoS, and return it."""
        reading = self._simulate_reading(line, sensor)
        qos     = SENSORS[sensor]["qos"]
        topic   = self._topic(line, sensor)
        payload = json.dumps(asdict(reading))
        self._client.publish(topic, payload, qos=qos)
        log.info(
            f"[{line}/{sensor}] value={reading.value} {reading.unit}"
            f"  QoS={qos}  seq={reading.seq}"
        )
        return reading

    def run(self, interval_s: float = 1.0) -> None:
        """Continuously publish all sensors until interrupted."""
        self.connect()
        log.info("Publishing started (Ctrl-C to stop)")
        try:
            while True:
                for line in LINES:
                    for sensor in SENSORS:
                        self.publish_reading(line, sensor)
                time.sleep(interval_s)
        except KeyboardInterrupt:
            log.info("Shutting down…")
        finally:
            self.disconnect()


if __name__ == "__main__":
    pub = SmartFactoryPublisher()
    pub.run()
