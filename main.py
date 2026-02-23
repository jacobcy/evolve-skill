import sys
import os
import argparse
import logging
import time
import asyncio

from core.genetic_extractor import GeneticExtractor
from core.docker_spawner import DockerSpawner
from core.trigger_monitor import TriggerMonitor
from core.handover_manager import HandoverManager
from core.economy_engine import EconomyEngine
from core.health_monitor import HealthMonitor
from core.events import EventBus
from core.notifier import NotificationDispatcher
from core.config import load_notifications_config
from core.mcp_server import MCPServer
from core.mcp_tools import TriggerEvolutionTool, GetHealthStatusTool, GetAncestryTool

def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


async def main():
    parser = argparse.ArgumentParser(description="OpenClaw Digital Life Evolution Controller")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--version", type=int, default=int(os.getenv("OPENCLAW_VERSION", 1)))
    parser.add_argument("--image", type=str, default="openclaw:latest")
    parser.add_argument("--interval", type=int, default=60, help="Main loop interval in seconds")

    args = parser.parse_args()
    setup_logging()

    # Paths
    config_path = "./config"
    skills_path = "./custom_skills"
    env_path = "./.env"
    log_path = "./logs/error.log"
    output_dir = "./dna_tmp"
    project_dir = "./project"
    shared_dir = "./shared"
    workspace_root = os.path.dirname(os.path.abspath(project_dir))

    # Initialize EventBus
    event_bus = EventBus()
    logging.info("EventBus initialized")

    # Initialize NotificationDispatcher from config
    notification_config_path = os.path.join(config_path, "notifications.yaml")
    if os.path.exists(notification_config_path):
        notification_config_obj = load_notifications_config(notification_config_path)
        notification_config = {}
        if notification_config_obj.webhook.get("enabled"):
            notification_config["webhook"] = {
                "url": notification_config_obj.webhook.get("url"),
                "headers": notification_config_obj.webhook.get("headers"),
                "timeout": notification_config_obj.webhook.get("timeout", 10.0)
            }
        if notification_config_obj.telegram.get("enabled"):
            notification_config["telegram"] = {
                "bot_token": notification_config_obj.telegram.get("bot_token"),
                "chat_id": notification_config_obj.telegram.get("chat_id"),
                "timeout": notification_config_obj.telegram.get("timeout", 10.0)
            }
    else:
        notification_config = {}

    notification_dispatcher = NotificationDispatcher(
        event_bus=event_bus,
        config=notification_config,
        rate_limit_minutes=5
    )
    await notification_dispatcher.start()
    logging.info("NotificationDispatcher started")

    # Initialize components with EventBus
    extractor = GeneticExtractor(config_path, skills_path, env_path, log_path, output_dir, workspace_root=workspace_root)
    spawner = DockerSpawner()
    monitor = TriggerMonitor(
        state_file=os.path.join(shared_dir, "trigger_state.json"),
        event_bus=event_bus
    )
    manager = HandoverManager(extractor, spawner, project_dir)

    # Digital Life components with EventBus
    economy = EconomyEngine(
        assets_file=os.path.join(shared_dir, "assets.json"),
        event_bus=event_bus
    )
    health = HealthMonitor(
        state_file=os.path.join(shared_dir, "health_state.json"),
        event_bus=event_bus
    )

    # Integrity components
    from core.integrity_checker import IntegrityChecker
    from core.truth_anchor import TruthAnchor
    checker = IntegrityChecker()
    anchor = TruthAnchor(os.path.join(shared_dir, "anchor_genes.json"))

    force_event = asyncio.Event()

    # Start MCP Server
    mcp_server = MCPServer(host="0.0.0.0", port=9001)
    mcp_server.register_tool(TriggerEvolutionTool(force_event=force_event, trigger_monitor=monitor))
    mcp_server.register_tool(GetHealthStatusTool(health_monitor=health))
    mcp_server.register_tool(GetAncestryTool(ancestry_file=os.path.join(shared_dir, "ancestry.json")))

    mcp_task = asyncio.create_task(mcp_server.start())

    logging.info(f"=== Digital Life System v{args.version} ===")
    logging.info(f"Balance: {economy.get_balance():.2f} | Health: {health.get_status()['health_score']:.2f}")

    # Main loop
    try:
        while True:
            # 1. Charge survival cost
            economy.charge_survival_cost(hours=args.interval / 3600)

            # 2. Check evolution triggers
            should_evolve = False
            evolve_reason = ""

            # Time-based trigger
            if monitor.check_triggers():
                should_evolve = True
                evolve_reason = "time_threshold"

            # Health-based trigger (stuck)
            if health.should_trigger_evolution():
                should_evolve = True
                evolve_reason = "stuck"
                monitor.emit_evolution_trigger("stuck", idle_hours=health.get_idle_hours())

            # Bankruptcy trigger
            if economy.check_bankruptcy():
                bankruptcy_hours = economy.get_bankruptcy_duration_hours()
                if bankruptcy_hours >= 24:
                    should_evolve = True
                    evolve_reason = "bankruptcy"
                    monitor.emit_evolution_trigger("bankruptcy", bankruptcy_hours=bankruptcy_hours)

            # Force flag from args OR from MCP Tool Event
            if args.force or force_event.is_set():
                should_evolve = True
                evolve_reason = "forced"
                monitor.emit_evolution_trigger("forced")

            if should_evolve:
                logging.info(f"Evolution triggered: {evolve_reason}")

                # Integrity checks
                if not checker.check_all():
                    logging.error("Evolution aborted: Integrity check failed")
                    await notification_dispatcher.stop()
                    sys.exit(1)

                anchor_genes = anchor.load_anchor()
                if not anchor.validate_integrity(anchor_genes):
                    logging.error("Evolution aborted: Truth Anchor breach")
                    await notification_dispatcher.stop()
                    sys.exit(1)

                try:
                    # Prepare evolution notes with economic and health info
                    economy_summary = economy.transfer_to_next_generation()
                    health_summary = health.prepare_for_next_generation()

                    manager.evolve(current_v=args.version, image=args.image)

                    # Stop notification dispatcher before exit
                    mcp_task.cancel() # Make sure to cancel server loop
                    await notification_dispatcher.stop()
                    break  # Exit after evolution
                except Exception as e:
                    logging.error(f"Evolution failed: {str(e)}")
                    mcp_task.cancel()
                    await notification_dispatcher.stop()
                    sys.exit(1)

            # Replaces time.sleep(args.interval)
            try:
                await asyncio.wait_for(force_event.wait(), timeout=args.interval)
            except asyncio.TimeoutError:
                pass # Interval elapsed naturally

    except KeyboardInterrupt:
        logging.info("Shutting down...")
        mcp_task.cancel()
        await notification_dispatcher.stop()


if __name__ == "__main__":
    asyncio.run(main())
