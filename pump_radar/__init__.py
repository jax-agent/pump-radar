"""pump-radar — Real-time pump.fun token monitor for Solana."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Callable

import websockets
import httpx

from pump_radar.alerts import Alert, AlertConfig, AlertEngine

__version__ = "0.1.0"
__all__ = ["PumpRadar", "Alert", "AlertConfig", "AlertEngine"]

WS_URI = "wss://pumpportal.fun/api/data"
SOL_PRICE_URL = "https://api.dexscreener.com/latest/dex/tokens/So11111111111111111111111111111111111111112"
RECONNECT_DELAY = 10
PING_INTERVAL = 30


async def fetch_sol_price() -> float:
    """Fetch current SOL/USD price from DexScreener. Falls back to 180."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(SOL_PRICE_URL)
            data = resp.json()
            return float(data["pairs"][0]["priceUsd"])
    except Exception:
        return 180.0


Callback = Callable[[dict[str, Any]], Any]
AlertCallback = Callable[[Alert], Any]


class PumpRadar:
    """Public async API for monitoring pump.fun tokens.

    Usage:
        radar = PumpRadar(on_token=print, on_alert=print)
        await radar.watch()
    """

    def __init__(
        self,
        on_token: Callback | None = None,
        on_trade: Callback | None = None,
        on_alert: AlertCallback | None = None,
        alert_config: AlertConfig | None = None,
    ) -> None:
        self.on_token = on_token
        self.on_trade = on_trade
        self.on_alert = on_alert
        self.alert_engine = AlertEngine(alert_config)
        self.sol_price: float = 180.0
        self._running = False

    async def _refresh_sol_price(self) -> None:
        """Periodically refresh SOL price every 60s."""
        while self._running:
            self.sol_price = await fetch_sol_price()
            await asyncio.sleep(60)

    def _fire_alerts(self, trade: dict) -> None:
        trade["sol_price"] = self.sol_price
        alerts = self.alert_engine.check_trade(trade)
        if self.on_alert:
            for alert in alerts:
                self.on_alert(alert)

    async def watch(self) -> None:
        """Subscribe to new token launches. Calls on_token for each new token."""
        self._running = True
        price_task = asyncio.create_task(self._refresh_sol_price())

        try:
            while self._running:
                try:
                    async with websockets.connect(WS_URI, ping_interval=PING_INTERVAL) as ws:
                        await ws.send(json.dumps({"method": "subscribeNewToken"}))
                        async for msg in ws:
                            if not self._running:
                                break
                            try:
                                data = json.loads(msg)
                            except json.JSONDecodeError:
                                continue
                            data["sol_price"] = self.sol_price
                            if self.on_token:
                                self.on_token(data)
                except Exception:
                    if self._running:
                        await asyncio.sleep(RECONNECT_DELAY)
        finally:
            self._running = False
            price_task.cancel()

    async def track(self, contract: str) -> None:
        """Subscribe to trades for a specific token. Calls on_trade and on_alert."""
        self._running = True
        price_task = asyncio.create_task(self._refresh_sol_price())

        try:
            while self._running:
                try:
                    async with websockets.connect(WS_URI, ping_interval=PING_INTERVAL) as ws:
                        await ws.send(json.dumps({
                            "method": "subscribeTokenTrade",
                            "keys": [contract],
                        }))
                        async for msg in ws:
                            if not self._running:
                                break
                            try:
                                data = json.loads(msg)
                            except json.JSONDecodeError:
                                continue
                            if self.on_trade:
                                data["sol_price"] = self.sol_price
                                self.on_trade(data)
                            self._fire_alerts(data)
                except Exception:
                    if self._running:
                        await asyncio.sleep(RECONNECT_DELAY)
        finally:
            self._running = False
            price_task.cancel()

    def stop(self) -> None:
        """Signal the monitor to stop."""
        self._running = False
