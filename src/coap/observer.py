"""
Module 1 Assignment — Task 2.2
CoAP Observer Client

Complete all TODO sections.

Run with:  python -m src.coap.observer
"""

import asyncio
import json
import logging
from datetime import datetime, timezone

import aiocoap
from aiocoap import Message, Code

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-8s  %(message)s")
log = logging.getLogger(__name__)

SERVER_BASE      = "coap://127.0.0.1"
OBSERVE_DURATION = 60   # seconds before clean deregister


class FactoryObserver:
    """Observes CoAP sensor resources and reassembles Block2 transfers."""

    def __init__(self):
        self._ctx = None
        self._last_seq: dict[str, int]   = {}   # uri -> last observe sequence number
        self._stale_count: dict[str, int] = {}  # uri -> stale notification count

    # ── Setup ──────────────────────────────────────────────────────────────────

    async def start(self) -> None:
        """Create the aiocoap client context."""
        self._ctx = await aiocoap.Context.create_client_context()

    async def stop(self) -> None:
        """Clean up the context."""
        if self._ctx:
            await self._ctx.shutdown()

    # ── Observation ────────────────────────────────────────────────────────────

    async def observe_resource(self, uri: str) -> None:
        """
        Subscribe to an observable CoAP resource and receive notifications
        for OBSERVE_DURATION seconds, then cleanly deregister.

        observe=0 means "please notify me of changes" (register).
        observe=1 means "stop notifying me" (deregister).
        """
        log.info(f"Registering observe on {uri}")

        # Build a GET request with observe=0 (register)
        request = Message(code=Code.GET, uri=uri, observe=0)

        # Send the request — pr is a RequestObservation object
        pr = self._ctx.request(request)

        # We use a timeout to stop observing after OBSERVE_DURATION seconds
        try:
            async def _read_observations():
                # Each time the server sends a new value, we get a response here
                async for response in pr.observation:
                    self._handle_notification(uri, response)

            # Run the loop with a timeout so it stops after 60 seconds
            await asyncio.wait_for(_read_observations(), timeout=OBSERVE_DURATION)

        except asyncio.TimeoutError:
            # Time's up — cancel the observation (sends observe=1 to server)
            pr.observation.cancel()
            log.info(f"Deregistered from {uri}")

        except Exception as e:
            log.error(f"Observation error on {uri}: {e}")
            try:
                pr.observation.cancel()
            except Exception:
                pass

    def _handle_notification(self, uri: str, response: Message) -> None:
        """
        Process one Observe notification from the server.

        CoAP Observe uses a sequence number to detect out-of-order or
        duplicate notifications. A "stale" notification has a sequence
        number equal to or lower than the last one we saw.
        """
        # Extract the Observe sequence number from the response options
        seq = response.opt.observe

        if seq is None:
            # No observe option — this is a plain response, not a notification
            return

        # ── Stale detection ───────────────────────────────────────────────────
        last = self._last_seq.get(uri, -1)

        # CoAP sequence numbers wrap around at 2^24 (16,777,216)
        # A simple check: if new seq <= last seq, it's stale (ignoring wrap)
        if last >= 0 and seq <= last:
            self._stale_count[uri] = self._stale_count.get(uri, 0) + 1
            log.warning(f"STALE notification on {uri}: seq={seq} <= last={last}")
            return  # Don't process stale values

        # Update the last-seen sequence number
        self._last_seq[uri] = seq

        # ── Parse and display ─────────────────────────────────────────────────
        try:
            data = json.loads(response.payload)
            log.info(
                f"[OBSERVE] {uri}  seq={seq}"
                f"  val={data.get('value')} {data.get('unit')}"
                f"  @ {data.get('ts', datetime.now(timezone.utc).isoformat())}"
            )
        except (json.JSONDecodeError, AttributeError):
            log.info(f"[OBSERVE] {uri}  seq={seq}  raw={response.payload!r}")

    # ── Block2 Transfer ────────────────────────────────────────────────────────

    async def fetch_manifest(self) -> None:
        """
        Fetch the /factory/manifest resource.

        The manifest is > 3 KB, so the server sends it in multiple CoAP
        blocks (Block2 transfer). aiocoap reassembles these blocks
        automatically — we just await the final complete response.
        """
        uri = f"{SERVER_BASE}/factory/manifest"
        log.info(f"Fetching manifest from {uri} ...")

        request  = Message(code=Code.GET, uri=uri)
        response = await self._ctx.request(request).response

        total_bytes = len(response.payload)
        log.info(f"Manifest received: {total_bytes} bytes")

        # Parse the JSON and count entries
        try:
            data  = json.loads(response.payload)
            # The manifest is either a list or a dict with a "firmware" key
            if isinstance(data, list):
                count = len(data)
            else:
                count = len(data.get("firmware", data))
            log.info(f"Firmware entries in manifest: {count}")
        except json.JSONDecodeError as e:
            log.error(f"Manifest JSON parse error: {e}")

        log.info("Block2 transfer complete")

    # ── Run ────────────────────────────────────────────────────────────────────

    async def run(self) -> None:
        """
        Main entry point:
        1. Observe both temperature resources concurrently for 60 seconds.
        2. Fetch the manifest (Block2 transfer).
        3. Print a final stale-notification summary.
        """
        await self.start()
        try:
            uri1 = f"{SERVER_BASE}/factory/line1/temperature"
            uri2 = f"{SERVER_BASE}/factory/line2/temperature"

            log.info("Starting concurrent observations on both temperature resources...")

            # asyncio.gather runs both coroutines at the same time
            await asyncio.gather(
                self.observe_resource(uri1),
                self.observe_resource(uri2),
            )

            # After observations finish, fetch the large manifest
            await self.fetch_manifest()

            # Print final stale summary
            print("\n── Stale Notification Summary ────────────────")
            for uri in [uri1, uri2]:
                count = self._stale_count.get(uri, 0)
                print(f"  {uri}: {count} stale notification(s)")
            print("──────────────────────────────────────────────\n")

        finally:
            await self.stop()


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    observer = FactoryObserver()
    asyncio.run(observer.run())