"""Alert engine for pump-radar — detects whale buys, pumps, dumps, and mcap milestones."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Alert:
    """A triggered alert."""

    type: str  # whale_buy, pump, dump, mcap_milestone, first_trade
    message: str
    token: str  # mint address
    severity: str = "info"  # info, warning, critical


@dataclass
class AlertConfig:
    """Configurable alert thresholds."""

    whale_sol: float = 2.0
    pump_pct: float = 50.0
    dump_pct: float = 40.0
    mcap_milestones: list[int] = field(default_factory=lambda: [50_000, 100_000, 500_000])


class AlertEngine:
    """Tracks per-token state and fires alerts when thresholds are crossed."""

    def __init__(self, config: AlertConfig | None = None) -> None:
        self.config = config or AlertConfig()
        # mint -> {peak_mcap, last_milestone, seen_first_trade}
        self._state: dict[str, dict] = {}

    def _get_state(self, mint: str) -> dict:
        if mint not in self._state:
            self._state[mint] = {
                "peak_mcap": 0.0,
                "last_milestone": 0,
                "seen_first_trade": False,
            }
        return self._state[mint]

    def check_trade(self, trade: dict) -> list[Alert]:
        """Check a trade event and return any triggered alerts."""
        alerts: list[Alert] = []
        mint = trade.get("mint", "")
        tx_type = trade.get("txType", "")
        sol_amount = float(trade.get("solAmount", 0))
        mcap = float(trade.get("marketCapSol", 0)) * float(trade.get("sol_price", 180))

        state = self._get_state(mint)

        # First trade
        if not state["seen_first_trade"]:
            state["seen_first_trade"] = True
            alerts.append(Alert(
                type="first_trade",
                message=f"First trade: {tx_type} {sol_amount:.4f} SOL | MCap ${mcap:,.0f}",
                token=mint,
                severity="info",
            ))

        # Whale buy
        if tx_type == "buy" and sol_amount >= self.config.whale_sol:
            alerts.append(Alert(
                type="whale_buy",
                message=f"Whale buy: {sol_amount:.3f} SOL | MCap ${mcap:,.0f}",
                token=mint,
                severity="critical",
            ))

        # Track peak mcap
        if mcap > state["peak_mcap"]:
            state["peak_mcap"] = mcap

        # Pump alert — mcap rose >pump_pct% above last recorded peak at alert time
        if state["peak_mcap"] > 0 and mcap > 0:
            # We alert when current mcap exceeds the peak at last alert by pump_pct
            pass  # handled via peak tracking below

        # Pump: if we just set a new peak that is pump_pct% above previous peak
        prev_peak = state.get("prev_alert_peak", 0)
        if prev_peak > 0 and mcap >= prev_peak * (1 + self.config.pump_pct / 100):
            pct = ((mcap / prev_peak) - 1) * 100
            alerts.append(Alert(
                type="pump",
                message=f"Pumping +{pct:.0f}% | MCap ${mcap:,.0f}",
                token=mint,
                severity="critical",
            ))
            state["prev_alert_peak"] = mcap
        elif prev_peak == 0 and mcap > 0:
            state["prev_alert_peak"] = mcap

        # Dump alert — mcap dropped >dump_pct% from peak
        if state["peak_mcap"] > 0 and mcap < state["peak_mcap"] * (1 - self.config.dump_pct / 100):
            pct = ((mcap / state["peak_mcap"]) - 1) * 100
            alerts.append(Alert(
                type="dump",
                message=f"Dump {pct:.0f}% from peak | MCap ${mcap:,.0f}",
                token=mint,
                severity="warning",
            ))
            # Reset peak so we don't spam
            state["peak_mcap"] = mcap

        # MCap milestones
        for milestone in self.config.mcap_milestones:
            if mcap >= milestone > state["last_milestone"]:
                state["last_milestone"] = milestone
                alerts.append(Alert(
                    type="mcap_milestone",
                    message=f"MCap hit ${milestone:,}! Current: ${mcap:,.0f}",
                    token=mint,
                    severity="warning",
                ))

        return alerts
