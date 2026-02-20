import os
import logging
from typing import List

class IntegrityChecker:
    """
    Performs pre-evolution diagnostics to prevent structural chaos.
    """
    def __init__(self, required_paths: List[str] = None):
        self.required_paths = required_paths or [
            "core",
            "bootstrapper",
            "shared",
            "templates",
            "main.py",
            "SKILL.md",
            "README.md"
        ]

    def check_all(self) -> bool:
        """
        Runs all integrity checks. Returns True if system is healthy.
        """
        healthy = True
        
        # 1. Path check
        if not self._check_required_paths():
            healthy = False
            
        # 2. Log size check
        if not self._check_log_sanity():
            healthy = False
            
        # 3. Directory depth check (Prevent inception/recursion)
        if not self._check_directory_sanity():
            healthy = False
            
        return healthy

    def _check_required_paths(self) -> bool:
        for path in self.required_paths:
            if not os.path.exists(path):
                logging.error(f"Integrity Check Failed: Missing required path '{path}'")
                return False
        return True

    def _check_log_sanity(self, max_mb: int = 50) -> bool:
        log_path = "./logs/error.log"
        if os.path.exists(log_path):
            size_mb = os.path.getsize(log_path) / (1024 * 1024)
            if size_mb > max_mb:
                logging.warning(f"Integrity Warning: Log file too large ({size_mb:.2f} MB). Consider rotation.")
                return False
        return True

    def _check_directory_sanity(self) -> bool:
        # Prevent "OpenClaw inside OpenClaw" recursive structures
        cwd = os.getcwd()
        depth = cwd.count(os.sep)
        if depth > 10:
            logging.error(f"Integrity Check Failed: Abnormal directory depth ({depth}). Potential recursion.")
            return False
        return True
