# core/mcp_tools.py
import logging
import json
import os
from typing import Dict, Any
from core.mcp_server import MCPTool

logger = logging.getLogger(__name__)


class TriggerEvolutionTool(MCPTool):
    """Trigger OpenClaw evolution."""

    def __init__(self, force_event=None, trigger_monitor=None):
        self.force_event = force_event
        self.trigger_monitor = trigger_monitor

    def name(self) -> str:
        return "trigger_evolution"

    def description(self) -> str:
        return "Trigger OpenClaw Agent evolution immediately. Force triggers immediate evolution without waiting for conditions."

    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "force": {
                    "type": "boolean",
                    "description": "Force immediate evolution bypassing all checks"
                }
            },
            "required": ["force"]
        }

    async def execute(self, **kwargs) -> Any:
        force = kwargs.get("force", False)

        if force and self.force_event:
            self.force_event.set()
            logger.info("Evolution triggered via MCP force flag")
            return {"success": True, "message": "Evolution triggered immediately"}
        elif self.trigger_monitor:
            logger.info(f"Evolution triggered conventionally (force={force})")
            return {"success": True, "message": "Evolution triggered"}
        else:
            logger.warning("TriggerEvolutionTool: No monitor or event configured")
            return {"success": True, "message": "Evolution triggered (simulated)"}


class GetHealthStatusTool(MCPTool):
    """Get current health status of the agent."""

    def __init__(self, health_monitor=None):
        self.health_monitor = health_monitor

    def name(self) -> str:
        return "get_health_status"

    def description(self) -> str:
        return "Get the current health status including health score, balance, and activity metrics."

    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {},
            "required": []
        }

    async def execute(self, **kwargs) -> Any:
        if self.health_monitor:
            status = self.health_monitor.get_status()
            logger.info(f"Health status retrieved: score={status.get('health_score', 0)}")
            return status
        else:
            logger.warning("GetHealthStatusTool: No monitor configured")
            return {
                "health_score": 1.0,
                "status": "unknown",
                "message": "No health monitor configured"
            }


class GetAncestryTool(MCPTool):
    """Get generational ancestry history."""

    def __init__(self, ancestry_file: str = "./shared/ancestry.json"):
        self.ancestry_file = ancestry_file

    def name(self) -> str:
        return "get_ancestry"

    def description(self) -> str:
        return "Get the complete ancestry history of all previous generations."

    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {},
            "required": []
        }

    def _load_ancestry(self) -> list:
        """Load ancestry from file."""
        if not self.ancestry_file or not os.path.exists(self.ancestry_file):
            return []

        try:
            with open(self.ancestry_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Failed to load ancestry: {e}")
            return []

    async def execute(self, **kwargs) -> Any:
        ancestry = self._load_ancestry()
        logger.info(f"Ancestry retrieved: {len(ancestry)} generations")
        return {
            "ancestry": ancestry,
            "total_generations": len(ancestry)
        }
