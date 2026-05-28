"""
Module 1 Assignment — Task 1.2
MQTT Wildcard Subscriber  (COMPLETED)
"""

import json
import logging
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import paho.mqtt.client as mqtt

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

BROKER_HOST  = "localhost"
BROKER_PORT  = 1883
CLIENT_ID    = "smartfactory-subscriber-001"

TOPIC_ALL        = "factory/#"              # all factory messages (# = multi-level wildcard)
TOPIC_TEMP       = "factory/+/temperature"  # any line temperature (+ = single-level wildcard)

CRITICAL_TEMP    = 85.0
SUMMARY_INTERVAL = 30   # seconds


class SmartFactorySubscriber:
    """Subscribes to SmartFactory sensor topics and processes incoming data."""

    def __init__(self, broker_host: str = BROKER_HOST, broker_port: int = BROKER_PORT):
        self.broker_host  = broker_host
        self.broker_port  = broker_port
        self._client      = mqtt.Client(client_id=CLIENT_ID, clean_session=False)
        self._msg_counts: dict[str, int] = defaultdict(int)
        self._last_summary = time.time()
        self._alerts_fired = 0

        self._client.on_connect = self.on_connect
        self._client.on_message = self.on_message

    def on_connect(self, client, userdata, flags: dict, rc: int) -> None:
        """Subscribe to topics on successful connect (subscriptions go here,
        not before connect, so they auto-restore after reconnection)."""
        if rc == 0:
            log.info("Connected to broker")
            client.subscribe(TOPIC_ALL, qos=1)          # all factory messages
            client.subscribe(TOPIC_TEMP, qos=2)         # temperature only, at QoS 2
            log.info(f"Subscribed to '{TOPIC_ALL}' (QoS 1) and '{TOPIC_TEMP}' (QoS 2)")
        else:
            log.error(f"Connection failed: rc={rc}")

    def on_message(self, client, userdata, msg: mqtt.MQTTMessage) -> None:
        """Entry point for every incoming message."""
        self._msg_counts[msg.topic] += 1
        # Try JSON, fall back to raw string
        try:
            payload = json.loads(msg.payload.decode())
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = msg.payload.decode(errors="replace")
        self._print_message(msg, payload)
        if msg.topic.endswith("/temperature"):
            self._check_temperature_alert(msg.topic, payload)
        if time.time() - self._last_summary >= SUMMARY_INTERVAL:
            self._print_summary()
            self._last_summary = time.time()

    def _print_message(self, msg: mqtt.MQTTMessage, payload: Any) -> None:
        """Print one formatted line per message."""
        ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
        if isinstance(payload, dict):
            val  = payload.get("value", "?")
            unit = payload.get("unit", "")
            display = f"{val}{unit}"
        else:
            display = str(payload)
        print(f"[{ts}] {msg.topic}  val={display}  QoS={msg.qos}  retain={bool(msg.retain)}")

    def _check_temperature_alert(self, topic: str, payload: Any) -> None:
        """Print a big warning box when temperature exceeds 85°C."""
        if not isinstance(payload, dict):
            return
        value = payload.get("value", 0)
        if value > CRITICAL_TEMP:
            self._alerts_fired += 1
            ts = payload.get("timestamp", datetime.now(timezone.utc).isoformat())
            print("╔══════════════════════════════════════╗")
            print(f"║  ⚠ CRITICAL ALERT — {topic}")
            print(f"║  Temperature: {value}°C  (threshold: {CRITICAL_TEMP}°C)")
            print(f"║  Time: {ts}")
            print("╚══════════════════════════════════════╝")

    def _print_summary(self) -> None:
        """Print per-topic message counts (runs every 30 seconds)."""
        print("── Message Summary ──────────────────────")
        for topic, count in sorted(self._msg_counts.items()):
            print(f"  {topic:<50}  {count:>6} msgs")
        total = sum(self._msg_counts.values())
        print(f"  Total: {total} messages  |  Alerts fired: {self._alerts_fired}")
        print("─────────────────────────────────────────")

    def run(self) -> None:
        """Connect and block until interrupted."""
        self._client.connect(self.broker_host, self.broker_port, keepalive=60)
        log.info("Listening for messages (Ctrl-C to stop)")
        try:
            self._client.loop_forever()
        except KeyboardInterrupt:
            log.info("Subscriber stopped")
        finally:
            self._client.disconnect()


if __name__ == "__main__":
    sub = SmartFactorySubscriber()
    sub.run()
