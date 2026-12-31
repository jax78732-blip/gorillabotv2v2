#!/usr/bin/env python3
"""Continuously monitor the GorillaBot website and report outages."""

from __future__ import annotations

import json
import logging
import os
import signal
import sys
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = os.getenv("WATCH_URL", "https://gorillabot.aclclouds.online")
INTERVAL = max(10, int(os.getenv("CHECK_INTERVAL", "60")))
TIMEOUT = max(3, int(os.getenv("REQUEST_TIMEOUT", "15")))
WEBHOOK = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
LOG_FILE = os.getenv("LOG_FILE", "monitor.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s UTC | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(LOG_FILE, encoding="utf-8")],
)
log = logging.getLogger("gorillabot-monitor")
running = True
last_state: str | None = None


def stop(_signum: int, _frame: object) -> None:
    global running
    running = False


def notify_discord(message: str) -> None:
    if not WEBHOOK:
        return
    payload = json.dumps({"content": message}).encode("utf-8")
    request = Request(
        WEBHOOK,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "GorillaBotWebsiteMonitor/1.0"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=TIMEOUT):
            pass
    except Exception as exc:
        log.warning("Discord notification failed: %s", exc)


def check_website() -> tuple[bool, str, float]:
    request = Request(
        URL,
        headers={"User-Agent": "GorillaBotWebsiteMonitor/1.0"},
        method="GET",
    )
    started = time.monotonic()
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            status = response.status
            response.read(1024)  # Read a small amount to confirm the response is usable.
        elapsed = (time.monotonic() - started) * 1000
        return 200 <= status < 400, f"HTTP {status}", elapsed
    except HTTPError as exc:
        elapsed = (time.monotonic() - started) * 1000
        return 200 <= exc.code < 400, f"HTTP {exc.code}", elapsed
    except (URLError, TimeoutError, OSError) as exc:
        elapsed = (time.monotonic() - started) * 1000
        reason = getattr(exc, "reason", exc)
        return False, str(reason), elapsed


def main() -> None:
    global last_state
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    log.info("GorillaBot website monitor started")
    log.info("Watching %s every %s seconds", URL, INTERVAL)
    if not WEBHOOK:
        log.info("Discord alerts are disabled (DISCORD_WEBHOOK_URL is not set)")

    while running:
        is_up, detail, latency = check_website()
        state = "UP" if is_up else "DOWN"
        log.info("%s | %s | %.0f ms", state, detail, latency)

        if last_state is None:
            notify_discord(f"🟢 GorillaBot monitor started: **{state}** — {URL} ({detail}, {latency:.0f} ms)")
        elif state != last_state:
            emoji = "🟢" if is_up else "🔴"
            message = f"{emoji} GorillaBot website is **{state}**: {URL} — {detail} ({latency:.0f} ms)"
            log.warning("Website state changed: %s", state)
            notify_discord(message)

        last_state = state
        for _ in range(INTERVAL):
            if not running:
                break
            time.sleep(1)

    log.info("Monitor stopped cleanly")


if __name__ == "__main__":
    main()
