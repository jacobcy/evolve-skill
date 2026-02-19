import os
import json
import logging
import asyncio
import datetime
from typing import List, Dict, Optional

from core.events import EventBus, Event


class EconomyEngine:
    """
    Manages digital life's assets and consumption.
    """

    DEFAULT_INITIAL_GRANT = 100.0
    DEFAULT_SURVIVAL_COST_PER_HOUR = 0.5

    def __init__(self, assets_file: str = "./shared/assets.json", event_bus: EventBus = None):
        self.assets_file = assets_file
        self.event_bus = event_bus
        self._initialize_assets()

    def _initialize_assets(self):
        """Load or create assets file."""
        if os.path.exists(self.assets_file):
            self._load_assets()
        else:
            self.assets = {
                "balance": self.DEFAULT_INITIAL_GRANT,
                "initial_grant": self.DEFAULT_INITIAL_GRANT,
                "survival_cost_per_hour": self.DEFAULT_SURVIVAL_COST_PER_HOUR,
                "earnings": [],
                "expenses": [],
                "investments": []
            }
            self._save_assets()
            logging.info(f"EconomyEngine: Created new assets file with {self.DEFAULT_INITIAL_GRANT} initial grant")

    def _load_assets(self):
        """Load assets from file."""
        with open(self.assets_file, 'r') as f:
            self.assets = json.load(f)

    def _save_assets(self):
        """Save assets to file."""
        os.makedirs(os.path.dirname(self.assets_file), exist_ok=True)
        with open(self.assets_file, 'w') as f:
            json.dump(self.assets, f, indent=2)

    def get_balance(self) -> float:
        """Return current balance."""
        return self.assets["balance"]

    def _check_and_emit_balance_events(self):
        """Check balance and emit events if thresholds crossed."""
        if not self.event_bus:
            return

        balance = self.assets["balance"]

        # Emit balance_critical if < 1
        if balance < 1:
            asyncio.create_task(
                self.event_bus.emit(Event("balance_critical", {
                    "balance": balance,
                    "title": "Balance Critical",
                    "message": f"Balance critically low: {balance:.2f}"
                }))
            )
        # Emit balance_low if < 10
        elif balance < 10:
            asyncio.create_task(
                self.event_bus.emit(Event("balance_low", {
                    "balance": balance,
                    "title": "Balance Low",
                    "message": f"Balance running low: {balance:.2f}"
                }))
            )

    def charge_survival_cost(self, hours: float = 1.0) -> Dict:
        """Charge survival cost for given hours."""
        cost = self.assets["survival_cost_per_hour"] * hours
        self.assets["balance"] -= cost
        expense = {
            "timestamp": datetime.datetime.now().isoformat(),
            "type": "survival",
            "amount": cost,
            "hours": hours
        }
        self.assets["expenses"].append(expense)
        self._save_assets()

        # Check and emit balance events
        self._check_and_emit_balance_events()

        logging.info(f"EconomyEngine: Charged survival cost {cost:.2f}, balance now {self.assets['balance']:.2f}")
        return expense

    def record_earning(self, source: str, amount: float, desc: str = "") -> Dict:
        """Record an earning."""
        self.assets["balance"] += amount
        earning = {
            "timestamp": datetime.datetime.now().isoformat(),
            "source": source,
            "amount": amount,
            "desc": desc
        }
        self.assets["earnings"].append(earning)
        self._save_assets()
        logging.info(f"EconomyEngine: Recorded earning {amount:.2f} from {source}, balance now {self.assets['balance']:.2f}")
        return earning

    def record_expense(self, expense_type: str, amount: float, **kwargs) -> Dict:
        """Record an expense."""
        if amount > self.assets["balance"]:
            logging.warning(f"EconomyEngine: Expense {amount:.2f} exceeds balance {self.assets['balance']:.2f}")

        self.assets["balance"] -= amount
        expense = {
            "timestamp": datetime.datetime.now().isoformat(),
            "type": expense_type,
            "amount": amount,
            **kwargs
        }
        self.assets["expenses"].append(expense)
        self._save_assets()

        # Check and emit balance events
        self._check_and_emit_balance_events()

        logging.info(f"EconomyEngine: Recorded expense {amount:.2f} for {expense_type}, balance now {self.assets['balance']:.2f}")
        return expense

    def check_bankruptcy(self) -> bool:
        """Check if balance is negative."""
        return self.assets["balance"] < 0

    def get_bankruptcy_duration_hours(self) -> float:
        """Return how long the agent has been bankrupt (0 if not bankrupt)."""
        if not self.check_bankruptcy():
            return 0.0

        # Find when balance went negative
        balance = self.assets["initial_grant"]
        bankrupt_since = None

        all_transactions = []
        for e in self.assets["earnings"]:
            all_transactions.append((e["timestamp"], e["amount"]))
        for e in self.assets["expenses"]:
            all_transactions.append((e["timestamp"], -e["amount"]))

        all_transactions.sort()

        for ts, amount in all_transactions:
            balance += amount
            if balance < 0 and bankrupt_since is None:
                bankrupt_since = datetime.datetime.fromisoformat(ts)

        if bankrupt_since:
            delta = datetime.datetime.now() - bankrupt_since
            return delta.total_seconds() / 3600

        return 0.0

    def get_summary(self) -> Dict:
        """Return summary of financial state."""
        return {
            "balance": self.assets["balance"],
            "total_earnings": sum(e["amount"] for e in self.assets["earnings"]),
            "total_expenses": sum(e["amount"] for e in self.assets["expenses"]),
            "earning_count": len(self.assets["earnings"]),
            "expense_count": len(self.assets["expenses"]),
            "is_bankrupt": self.check_bankruptcy(),
            "bankruptcy_hours": self.get_bankruptcy_duration_hours()
        }

    def transfer_to_next_generation(self) -> Dict:
        """Prepare assets for transfer to next generation."""
        summary = self.get_summary()
        summary["transferred_at"] = datetime.datetime.now().isoformat()
        logging.info(f"EconomyEngine: Transferring assets - Balance: {summary['balance']:.2f}")
        return {
            "balance": self.assets["balance"],
            "inheritance_summary": summary
        }

    def receive_from_previous_generation(self, inheritance: Dict):
        """Receive assets from previous generation."""
        if inheritance:
            self.assets["balance"] = inheritance.get("balance", 0)
            self.assets["initial_grant"] = 0  # No new grant, living on inheritance
            self._save_assets()
            logging.info(f"EconomyEngine: Received inheritance - Balance: {self.assets['balance']:.2f}")
