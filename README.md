# pump-radar

[![PyPI](https://img.shields.io/pypi/v/pump-radar)](https://pypi.org/project/pump-radar/)
[![Python](https://img.shields.io/pypi/pyversions/pump-radar)](https://pypi.org/project/pump-radar/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Real-time pump.fun token monitor for Solana. Stream new token launches, detect whale buys, track pumps & dumps — all from your terminal.

## Install

```bash
pip install pump-radar
```

## CLI Usage

### Watch new token launches

```bash
pump-radar watch
```

```
pump-radar starting... (Ctrl+C to quit)

┌─ Alerts ─────────────────────────────────────────────────┐
│  Whale buy: 3.500 SOL | MCap $12,400                    │
│  MCap hit $50,000! Current: $51,200                      │
└──────────────────────────────────────────────────────────┘
┌─ pump-radar  |  New Token Launches ──────────────────────┐
│ Time     Name            Ticker   MCap    Dev Buy  Mint  │
│ 14:02:31 CatCoin         $CAT   $8,200  1.50 SOL  7xKp… │
│ 14:02:28 DogWifShades    $DWS   $5,100  0.80 SOL  3mNq… │
│ 14:02:25 SolanaMonke     $SMONK $3,400  2.00 SOL  9pRx… │
└──────────────────────────────────────────────────────────┘
```

### Track a specific token

```bash
pump-radar track <CONTRACT_ADDRESS>
```

Shows a live trade stream with buy/sell events, SOL amounts, market cap, and alerts for whale activity.

### Options

```bash
pump-radar watch --whale 5.0    # Whale alert at 5+ SOL buys
pump-radar watch --pump 100     # Pump alert at +100%
pump-radar watch --dump 30      # Dump alert at -30%
```

## Python API

```python
import asyncio
from pump_radar import PumpRadar, AlertConfig

def on_token(data):
    print(f"New token: {data.get('name')} (${data.get('symbol')})")

def on_alert(alert):
    print(f"ALERT [{alert.severity}]: {alert.message}")

radar = PumpRadar(
    on_token=on_token,
    on_alert=on_alert,
    alert_config=AlertConfig(whale_sol=3.0),
)

asyncio.run(radar.watch())
```

### Track a specific token

```python
import asyncio
from pump_radar import PumpRadar

def on_trade(data):
    side = data.get("txType", "?").upper()
    sol = float(data.get("solAmount", 0))
    print(f"{side} {sol:.4f} SOL")

radar = PumpRadar(on_trade=on_trade)
asyncio.run(radar.track("CONTRACT_ADDRESS_HERE"))
```

## Features

- **Real-time WebSocket feed** from pumpportal.fun — sub-second latency
- **New token launches** — see every pump.fun token the moment it's created
- **Whale detection** — alerts when buys exceed threshold (default 2 SOL)
- **Pump/dump alerts** — configurable percentage thresholds
- **MCap milestones** — alerts at $50k, $100k, $500k
- **Live SOL price** — fetches from DexScreener for accurate USD values
- **Beautiful terminal UI** — Rich-powered tables with color-coded buys/sells
- **Auto-reconnect** — handles dropped WebSocket connections gracefully
- **Clean async API** — `PumpRadar` class with callback-based design

## Alert Thresholds

| Alert | Default | Description |
|-------|---------|-------------|
| Whale buy | 2 SOL | Large single buy |
| Pump | +50% | Price surge from baseline |
| Dump | -40% | Price drop from peak |
| MCap milestones | $50k, $100k, $500k | Market cap checkpoints |

## Data Source

Token data streamed via WebSocket from [pumpportal.fun](https://pumpportal.fun).
SOL/USD price from [DexScreener](https://dexscreener.com).

## Contributing

PRs welcome. Keep it clean — type hints, async/await, no heavy deps.

## License

[MIT](LICENSE)
