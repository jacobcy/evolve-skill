import os
import json
import datetime
import logging
from typing import Optional

class TriggerMonitor:
    """
    Evaluates if natural selection triggers have been met.
    Persists state to survive container restarts.
    """
    def __init__(self, state_file: str = "./shared/trigger_state.json",
                 age_threshold_days: int = 7, fail_threshold: int = 10):
        self.state_file = state_file
        self.age_threshold_days = age_threshold_days
        self.fail_threshold = fail_threshold
        self._load_state()

    def _load_state(self):
        """Load state from file or create new state."""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    self.start_time = datetime.datetime.fromisoformat(state['start_time'])
                    self.error_count = state['error_count']
                    logging.info(f"TriggerMonitor: Loaded state from {self.state_file}")
                    return
            except Exception as e:
                logging.warning(f"TriggerMonitor: Failed to load state: {e}")

        # Create new state
        self.start_time = datetime.datetime.now()
        self.error_count = 0
        self._save_state()

    def _save_state(self):
        """Persist state to file."""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        state = {
            'start_time': self.start_time.isoformat(),
            'error_count': self.error_count
        }
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)

    def check_triggers(self) -> bool:
        # 1. Natural Lifetime
        age = datetime.datetime.now() - self.start_time
        if age.days >= self.age_threshold_days:
            logging.info(f"Trigger: Natural life reached ({age.days} days)")
            return True

        # 2. Survival Pressure
        if self.error_count >= self.fail_threshold:
            logging.info(f"Trigger: Survival pressure ({self.error_count} failures)")
            return True

        return False

    def record_failure(self):
        self.error_count += 1
        self._save_state()
        logging.info(f"TriggerMonitor: Recorded failure, count now {self.error_count}")

    def get_uptime_hours(self) -> float:
        """Return uptime in hours."""
        delta = datetime.datetime.now() - self.start_time
        return delta.total_seconds() / 3600
