import os
import json
import logging
import asyncio
import datetime
from typing import List, Dict, Optional
from enum import Enum

from core.events import EventBus, Event

class HealthStatus(Enum):
    HEALTHY = "healthy"
    DECLINING = "declining"
    STUCK = "stuck"
    CRITICAL = "critical"

class HealthMonitor:
    """
    Tracks agent activity and detects stuck/declining states.
    """

    IDLE_THRESHOLD_HOURS = 6.0      # Hours without activity = idle
    STUCK_THRESHOLD_HOURS = 24.0    # Hours idle = stuck
    ACTIVITY_WINDOW_HOURS = 24.0    # Window for activity rate calculation

    def __init__(self, state_file: str = "./shared/health_state.json", event_bus: EventBus = None):
        self.state_file = state_file
        self.event_bus = event_bus
        self._initialize_state()

    def _initialize_state(self):
        """Load or create health state."""
        if os.path.exists(self.state_file):
            self._load_state()
        else:
            self.state = {
                "generation": 1,
                "start_time": datetime.datetime.now().isoformat(),
                "last_activity": datetime.datetime.now().isoformat(),
                "activity_log": [],
                "metrics": {
                    "total_activities": 0,
                    "exploration_count": 0,
                    "creation_count": 0,
                    "learning_count": 0,
                    "idle_hours": 0.0
                },
                "health_score": 1.0,
                "status": HealthStatus.HEALTHY.value
            }
            self._save_state()
            logging.info("HealthMonitor: Initialized new health state")

    def _load_state(self):
        """Load state from file."""
        with open(self.state_file, 'r') as f:
            self.state = json.load(f)

    def _save_state(self):
        """Save state to file."""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)

    def log_activity(self, activity_type: str, desc: str) -> Dict:
        """Log an activity and update metrics."""
        now = datetime.datetime.now()
        activity = {
            "timestamp": now.isoformat(),
            "type": activity_type,
            "desc": desc
        }
        self.state["activity_log"].append(activity)
        self.state["last_activity"] = now.isoformat()

        # Update metrics
        self.state["metrics"]["total_activities"] += 1
        if activity_type in self.state["metrics"]:
            self.state["metrics"][f"{activity_type}_count"] = \
                self.state["metrics"].get(f"{activity_type}_count", 0) + 1

        # Trim old activities (keep last 100)
        if len(self.state["activity_log"]) > 100:
            self.state["activity_log"] = self.state["activity_log"][-100:]

        self._update_health_score()
        self._save_state()

        logging.info(f"HealthMonitor: Logged activity '{activity_type}': {desc}")
        return activity

    def _update_health_score(self):
        """Calculate health score based on recent activity."""
        now = datetime.datetime.now()
        last_activity = datetime.datetime.fromisoformat(self.state["last_activity"])
        idle_hours = (now - last_activity).total_seconds() / 3600

        self.state["metrics"]["idle_hours"] = idle_hours

        # Calculate activity rate (activities per hour in last 24h)
        window_start = now - datetime.timedelta(hours=self.ACTIVITY_WINDOW_HOURS)
        recent_activities = [
            a for a in self.state["activity_log"]
            if datetime.datetime.fromisoformat(a["timestamp"]) > window_start
        ]
        activity_rate = len(recent_activities) / self.ACTIVITY_WINDOW_HOURS

        # Health score calculation
        idle_penalty = min(idle_hours / self.STUCK_THRESHOLD_HOURS, 0.5)
        activity_bonus = min(activity_rate * 0.1, 0.3)

        health_score = 1.0 - idle_penalty + activity_bonus
        health_score = max(0.0, min(1.0, health_score))

        old_status = self.state.get("status", HealthStatus.HEALTHY.value)
        self.state["health_score"] = round(health_score, 2)

        # Update status and emit events
        if idle_hours >= self.STUCK_THRESHOLD_HOURS:
            self.state["status"] = HealthStatus.STUCK.value
            # Emit health_stuck event if status changed
            if old_status != HealthStatus.STUCK.value and self.event_bus:
                asyncio.create_task(
                    self.event_bus.emit(Event("health_stuck", {
                        "idle_hours": idle_hours,
                        "health_score": health_score,
                        "title": "Agent Stuck",
                        "message": f"Agent has been idle for {idle_hours:.1f} hours"
                    }))
                )
        elif idle_hours >= self.IDLE_THRESHOLD_HOURS:
            self.state["status"] = HealthStatus.DECLINING.value
            # Emit health_declining event
            if self.event_bus:
                asyncio.create_task(
                    self.event_bus.emit(Event("health_declining", {
                        "idle_hours": idle_hours,
                        "health_score": health_score,
                        "title": "Health Declining",
                        "message": f"Agent idle for {idle_hours:.1f} hours, health score {health_score:.2f}"
                    }))
                )
        elif health_score < 0.3:
            self.state["status"] = HealthStatus.CRITICAL.value
        else:
            self.state["status"] = HealthStatus.HEALTHY.value

    def get_idle_hours(self) -> float:
        """Return hours since last activity."""
        last_activity = datetime.datetime.fromisoformat(self.state["last_activity"])
        return (datetime.datetime.now() - last_activity).total_seconds() / 3600

    def is_stuck(self) -> bool:
        """Check if agent is stuck (no activity for STUCK_THRESHOLD_HOURS)."""
        return self.get_idle_hours() >= self.STUCK_THRESHOLD_HOURS

    def should_trigger_evolution(self) -> bool:
        """Check if health status should trigger early evolution."""
        return self.is_stuck()

    def get_status(self) -> Dict:
        """Return current health status."""
        self._update_health_score()
        return {
            "generation": self.state["generation"],
            "start_time": self.state["start_time"],
            "last_activity": self.state["last_activity"],
            "idle_hours": self.get_idle_hours(),
            "health_score": self.state["health_score"],
            "status": self.state["status"],
            "metrics": self.state["metrics"]
        }

    def prepare_for_next_generation(self) -> Dict:
        """Prepare health summary for transfer."""
        return {
            "final_health_score": self.state["health_score"],
            "total_activities": self.state["metrics"]["total_activities"],
            "activity_breakdown": {
                "exploration": self.state["metrics"].get("exploration_count", 0),
                "creation": self.state["metrics"].get("creation_count", 0),
                "learning": self.state["metrics"].get("learning_count", 0)
            }
        }

    def start_new_generation(self, generation: int):
        """Initialize state for a new generation."""
        self.state["generation"] = generation
        self.state["start_time"] = datetime.datetime.now().isoformat()
        self.state["last_activity"] = datetime.datetime.now().isoformat()
        self.state["activity_log"] = []
        self.state["metrics"] = {
            "total_activities": 0,
            "exploration_count": 0,
            "creation_count": 0,
            "learning_count": 0,
            "idle_hours": 0.0
        }
        self.state["health_score"] = 1.0
        self.state["status"] = HealthStatus.HEALTHY.value
        self._save_state()
        logging.info(f"HealthMonitor: Started generation {generation}")
