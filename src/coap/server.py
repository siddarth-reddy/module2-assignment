"""
Module 1 Assignment — Task 2.1
CoAP Sensor Resource Server

Complete all TODO sections. The resource classes must match the
URIs and behaviours listed in the assignment spec.

Run with:  python -m src.coap.server
"""

import asyncio
import json
import logging
import random
from datetime import datetime, timezone

import aiocoap
import aiocoap.resource as resource
from aiocoap import Code, Message

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-8s  %(message)s")
log = logging.getLogger(__name__)

# ── Sensor simulation helpers ─────────────────────────────────────────────────

SENSOR_CONFIG = {
    "temperature": {"unit": "C",    "base": 70.0, "noise": 3.0},
    "vibration":   {"unit": "mm/s", "base": 1.2,  "noise": 0.3},
    "power":       {"unit": "kW",   "base": 45.0, "noise": 5.0},
}

def _sim(sensor: str) -> dict:
    """Generate a simulated sensor reading with small random noise."""
    cfg = SENSOR_CONFIG[sensor]
    return {
        "value": round(cfg["base"] + random.gauss(0, cfg["noise"]), 3),
        "unit":  cfg["unit"],
        "ts":    datetime.now(timezone.utc).isoformat(),
    }

def _json(data: dict) -> bytes:
    """Serialize a dict to UTF-8 JSON bytes."""
    return json.dumps(data).encode()


# ── Observable Sensor Resource ────────────────────────────────────────────────

class SensorResource(resource.ObservableResource):
    """
    Represents one sensor on one production line.
    Clients can subscribe with CoAP Observe (observe=0) and receive
    a new reading every 5 seconds automatically.
    """

    def __init__(self, line: str, sensor_type: str):
        super().__init__()
        self.line        = line
        self.sensor_type = sensor_type
        # Start with one simulated reading immediately
        self._reading    = _sim(sensor_type)

        # Start the background loop — asyncio.ensure_future schedules
        # the coroutine to run in the event loop without blocking here.
        asyncio.ensure_future(self._update_loop())

    async def _update_loop(self) -> None:
        """
        Background task: every 5 seconds, simulate a new reading
        and notify all registered observers.
        """
        while True:
            await asyncio.sleep(5)
            self._reading = _sim(self.sensor_type)
            log.debug(
                f"[{self.line}/{self.sensor_type}] updated → {self._reading['value']}"
            )
            # This call pushes the new value to all subscribed observers
            self.updated_state()

    async def render_get(self, request: Message) -> Message:
        """
        Handle a GET request (or an Observe notification trigger).
        Returns the current sensor reading as JSON with Content-Format 50.
        """
        payload = _json({
            **self._reading,
            "line":   self.line,
            "sensor": self.sensor_type,
        })
        return Message(
            code=Code.CONTENT,
            payload=payload,
            content_format=50,   # 50 = application/json in CoAP
        )


# ── Actuator Resource ─────────────────────────────────────────────────────────

class ActuatorResource(resource.Resource):
    """
    Represents the cooling fan actuator for a production line.
    Supports GET (read current state) and PUT (set ON or OFF).
    """

    def __init__(self):
        super().__init__()
        self._state = "OFF"   # Fan starts OFF

    async def render_get(self, request: Message) -> Message:
        """Return the current fan state as JSON."""
        return Message(
            code=Code.CONTENT,
            payload=_json({"state": self._state}),
            content_format=50,
        )

    async def render_put(self, request: Message) -> Message:
        """
        Accept a PUT with payload {"state": "ON"} or {"state": "OFF"}.
        Returns 2.04 Changed on success, 4.00 Bad Request on invalid input.
        """
        try:
            data = json.loads(request.payload)
            new_state = data.get("state")

            # Only accept exactly "ON" or "OFF"
            if new_state not in ("ON", "OFF"):
                return Message(code=Code.BAD_REQUEST,
                               payload=b'state must be "ON" or "OFF"')

            self._state = new_state
            log.info(f"Fan actuator set to {self._state}")

            return Message(
                code=Code.CHANGED,
                payload=_json({"state": self._state}),
                content_format=50,
            )

        except (json.JSONDecodeError, AttributeError):
            return Message(code=Code.BAD_REQUEST,
                           payload=b"Invalid JSON payload")


# ── Block-wise Manifest Resource ──────────────────────────────────────────────

class ManifestResource(resource.Resource):
    """
    Returns a large firmware manifest (>= 3 KB) that forces CoAP
    to use Block2 transfer (chunking the response into multiple packets).
    aiocoap handles the chunking automatically — we just return the full payload.
    """

    async def render_get(self, request: Message) -> Message:
        """Return a >= 3 KB JSON firmware manifest to trigger Block2 transfer."""
        # Build 60 firmware entries — each is ~120 bytes of JSON, giving ~7 KB total
        entries = []
        for i in range(60):
            entries.append({
                "id":          f"sensor-fw-{i:03d}",
                "version":     f"2.{i // 10}.{i % 10}",
                "checksum":    f"sha256:{'a' * 32}{i:04x}",
                "url":         f"https://fw.smartfactory.io/v2/sensor-{i:03d}.bin",
                "size_bytes":  65536 + i * 512,
                "target":      f"line{(i % 2) + 1}",
                "sensor_type": ["temperature", "vibration", "power"][i % 3],
                "release_date": f"2024-0{(i % 9) + 1}-{(i % 28) + 1:02d}",
                "mandatory":   i % 5 == 0,
            })

        manifest = {
            "version":   "2.0",
            "generated": datetime.now(timezone.utc).isoformat(),
            "firmware":  entries,
        }

        payload = _json(manifest)

        # Safety check — assignment requires >= 3072 bytes
        assert len(payload) >= 3072, (
            f"Manifest payload too small: {len(payload)} bytes (need >= 3072)"
        )

        log.info(f"Serving manifest: {len(payload)} bytes across Block2 chunks")

        return Message(
            code=Code.CONTENT,
            payload=payload,
            content_format=50,
        )


# ── Resource Tree & Server Setup ──────────────────────────────────────────────

async def build_server() -> aiocoap.Context:
    """
    Register all resources and start the CoAP server.
    Returns the server context (used by tests to shut it down cleanly).
    """
    root = resource.Site()

    # ── Factory sensor resources ──────────────────────────────────────────
    root.add_resource(
        ["factory", "line1", "temperature"],
        SensorResource("line1", "temperature")
    )
    root.add_resource(
        ["factory", "line1", "vibration"],
        SensorResource("line1", "vibration")
    )
    root.add_resource(
        ["factory", "line1", "power"],
        SensorResource("line1", "power")
    )
    root.add_resource(
        ["factory", "line2", "temperature"],
        SensorResource("line2", "temperature")
    )

    # ── Actuator resource ─────────────────────────────────────────────────
    root.add_resource(
        ["actuator", "line1", "fan"],
        ActuatorResource()
    )

    # ── Large manifest resource (triggers Block2) ─────────────────────────
    root.add_resource(
        ["factory", "manifest"],
        ManifestResource()
    )

    # ── Discovery resource — lists all available resources ────────────────
    # Any CoAP client can GET /.well-known/core to discover what's available
    root.add_resource(
        [".well-known", "core"],
        resource.WKCResource(root.get_resources_as_linkheader)
    )

    context = await aiocoap.Context.create_server_context(root, bind=("127.0.0.1", 5683))
    return context


async def main() -> None:
    context = await build_server()
    log.info("CoAP server running on coap://localhost:5683")
    log.info("Resources:")
    log.info("  GET  coap://localhost/factory/line1/temperature  (observable)")
    log.info("  GET  coap://localhost/factory/line1/vibration    (observable)")
    log.info("  GET  coap://localhost/factory/line1/power")
    log.info("  GET  coap://localhost/factory/line2/temperature  (observable)")
    log.info("  GET/PUT  coap://localhost/actuator/line1/fan")
    log.info("  GET  coap://localhost/factory/manifest           (Block2)")
    await asyncio.get_event_loop().create_future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())
