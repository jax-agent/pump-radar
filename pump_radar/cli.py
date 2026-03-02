"""CLI for pump-radar — beautiful terminal UI powered by Rich + Click."""

from __future__ import annotations

import asyncio
from datetime import datetime

import click
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from pump_radar import PumpRadar, Alert, AlertConfig

console = Console()
MAX_ROWS = 30
MAX_ALERTS = 8


def _shorten(s: str, n: int = 20) -> str:
    return s[:n] + "..." if len(s) > n else s


def _build_token_table(tokens: list[dict]) -> Table:
    table = Table(
        title="pump-radar  |  New Token Launches",
        title_style="bold cyan",
        border_style="bright_black",
        expand=True,
    )
    table.add_column("Time", style="dim", width=8)
    table.add_column("Name", style="bold white", max_width=20)
    table.add_column("Ticker", style="bold yellow")
    table.add_column("MCap", justify="right", style="green")
    table.add_column("Dev Buy", justify="right", style="cyan")
    table.add_column("Mint", style="dim", max_width=16)

    for t in tokens[-MAX_ROWS:]:
        ts = t.get("_time", "")
        name = _shorten(t.get("name", "?"), 20)
        symbol = t.get("symbol", "?")
        sol_price = float(t.get("sol_price", 180))
        mcap_sol = float(t.get("marketCapSol", 0))
        mcap = mcap_sol * sol_price
        dev_sol = float(t.get("initialBuy", 0))
        mint = t.get("mint", "")[:12] + "..."

        mcap_str = f"${mcap:,.0f}"
        dev_str = f"{dev_sol:.2f} SOL" if dev_sol else "-"

        table.add_row(ts, name, f"${symbol}", mcap_str, dev_str, mint)

    return table


def _build_alert_panel(alerts: list[Alert]) -> Panel:
    if not alerts:
        return Panel(Text("Waiting for alerts...", style="dim"), title="Alerts", border_style="bright_black")

    lines = Text()
    for a in alerts[-MAX_ALERTS:]:
        if a.severity == "critical":
            style = "bold red"
        elif a.severity == "warning":
            style = "yellow"
        else:
            style = "white"
        lines.append(f"  {a.message}\n", style=style)

    return Panel(lines, title="Alerts", border_style="red" if alerts else "bright_black")


def _build_trade_table(trades: list[dict], sol_price: float) -> Table:
    table = Table(
        title="pump-radar  |  Trade Stream",
        title_style="bold cyan",
        border_style="bright_black",
        expand=True,
    )
    table.add_column("Time", style="dim", width=8)
    table.add_column("Type", width=5)
    table.add_column("SOL", justify="right", style="cyan")
    table.add_column("MCap", justify="right")
    table.add_column("Trader", style="dim", max_width=16)

    for t in trades[-MAX_ROWS:]:
        ts = t.get("_time", "")
        tx_type = t.get("txType", "?").upper()
        sol_amount = float(t.get("solAmount", 0))
        mcap_sol = float(t.get("marketCapSol", 0))
        mcap = mcap_sol * sol_price
        trader = (t.get("traderPublicKey", "") or "")[:12] + "..."

        type_style = "bold green" if tx_type == "BUY" else "bold red"
        mcap_style = "green" if tx_type == "BUY" else "red"

        table.add_row(
            ts,
            Text(tx_type, style=type_style),
            f"{sol_amount:.4f}",
            Text(f"${mcap:,.0f}", style=mcap_style),
            trader,
        )

    return table


@click.group()
def main() -> None:
    """pump-radar — Real-time pump.fun token monitor for Solana."""


@main.command()
@click.option("--whale", default=2.0, help="Whale buy threshold in SOL")
@click.option("--pump", "pump_pct", default=50.0, help="Pump alert percentage")
@click.option("--dump", "dump_pct", default=40.0, help="Dump alert percentage")
def watch(whale: float, pump_pct: float, dump_pct: float) -> None:
    """Stream new token launches in real-time."""
    tokens: list[dict] = []
    alerts: list[Alert] = []
    config = AlertConfig(whale_sol=whale, pump_pct=pump_pct, dump_pct=dump_pct)

    def on_token(data: dict) -> None:
        data["_time"] = datetime.now().strftime("%H:%M:%S")
        tokens.append(data)

    def on_alert(alert: Alert) -> None:
        alerts.append(alert)

    radar = PumpRadar(on_token=on_token, on_alert=on_alert, alert_config=config)

    async def run() -> None:
        with Live(console=console, refresh_per_second=4) as live:
            task = asyncio.create_task(radar.watch())
            try:
                while True:
                    from rich.layout import Layout
                    layout = Layout()
                    layout.split_column(
                        Layout(_build_alert_panel(alerts), size=min(len(alerts[-MAX_ALERTS:]) + 4, 12)),
                        Layout(_build_token_table(tokens)),
                    )
                    live.update(layout)
                    await asyncio.sleep(0.25)
            except (KeyboardInterrupt, asyncio.CancelledError):
                radar.stop()
                task.cancel()

    console.print("[bold cyan]pump-radar[/] starting... (Ctrl+C to quit)\n")
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
    console.print("\n[dim]pump-radar stopped.[/]")


@main.command()
@click.argument("contract")
@click.option("--whale", default=2.0, help="Whale buy threshold in SOL")
@click.option("--pump", "pump_pct", default=50.0, help="Pump alert percentage")
@click.option("--dump", "dump_pct", default=40.0, help="Dump alert percentage")
def track(contract: str, whale: float, pump_pct: float, dump_pct: float) -> None:
    """Track trades for a specific token by contract address."""
    trades: list[dict] = []
    alerts: list[Alert] = []
    config = AlertConfig(whale_sol=whale, pump_pct=pump_pct, dump_pct=dump_pct)
    sol_price_ref: list[float] = [180.0]

    def on_trade(data: dict) -> None:
        data["_time"] = datetime.now().strftime("%H:%M:%S")
        sol_price_ref[0] = float(data.get("sol_price", 180))
        trades.append(data)

    def on_alert(alert: Alert) -> None:
        alerts.append(alert)

    radar = PumpRadar(on_trade=on_trade, on_alert=on_alert, alert_config=config)

    async def run() -> None:
        with Live(console=console, refresh_per_second=4) as live:
            task = asyncio.create_task(radar.track(contract))
            try:
                while True:
                    from rich.layout import Layout
                    layout = Layout()
                    layout.split_column(
                        Layout(_build_alert_panel(alerts), size=min(len(alerts[-MAX_ALERTS:]) + 4, 12)),
                        Layout(_build_trade_table(trades, sol_price_ref[0])),
                    )
                    live.update(layout)
                    await asyncio.sleep(0.25)
            except (KeyboardInterrupt, asyncio.CancelledError):
                radar.stop()
                task.cancel()

    console.print(f"[bold cyan]pump-radar[/] tracking [yellow]{contract[:16]}...[/] (Ctrl+C to quit)\n")
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
    console.print("\n[dim]pump-radar stopped.[/]")


if __name__ == "__main__":
    main()
