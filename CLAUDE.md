# pump-radar

Real-time pump.fun token monitor for Solana. Open source tool for traders and devs.

## Mission
Build a clean, well-documented Python package that any Solana dev can `pip install pump-radar` and use.

## Stack
- Python 3.10+
- websockets library (async WebSocket)
- httpx for REST calls (DexScreener, pumpportal API)
- rich for terminal output (beautiful CLI)
- No heavy dependencies

## Key Features to Build
1. Real-time WebSocket feed from pumpportal.fun
2. CLI monitor: `pump-radar watch` — streams new token launches to terminal
3. Alerts: first trade, whale buy (>2 SOL), +50% pump, -40% dump, $50k mcap
4. Portfolio tracker: `pump-radar track <contract>` — watch a specific token
5. Clean Python API: `from pump_radar import PumpRadar`

## Existing Reference Code
- /root/projects/ant-token/monitor.py — has working WebSocket connection to pumpportal.fun
- Uses: wss://pumpportal.fun/api/data

## Quality Standards
- README must be excellent (people star repos for good READMEs)
- Include usage examples, installation, screenshots section
- MIT license
- pyproject.toml (modern Python packaging)
- Type hints throughout
- async/await for WebSocket handling
