import sys
import os
import argparse
import logging
import time
from core.genetic_extractor import GeneticExtractor
from core.docker_spawner import DockerSpawner
from core.trigger_monitor import TriggerMonitor
from core.handover_manager import HandoverManager
from core.economy_engine import EconomyEngine
from core.health_monitor import HealthMonitor

def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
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

    # Initialize components
    extractor = GeneticExtractor(config_path, skills_path, env_path, log_path, output_dir, workspace_root=workspace_root)
    spawner = DockerSpawner()
    monitor = TriggerMonitor(state_file=os.path.join(shared_dir, "trigger_state.json"))
    manager = HandoverManager(extractor, spawner, project_dir)

    # New Digital Life components
    economy = EconomyEngine(assets_file=os.path.join(shared_dir, "assets.json"))
    health = HealthMonitor(state_file=os.path.join(shared_dir, "health_state.json"))

    # Integrity components
    from core.integrity_checker import IntegrityChecker
    from core.truth_anchor import TruthAnchor
    checker = IntegrityChecker()
    anchor = TruthAnchor(os.path.join(shared_dir, "anchor_genes.json"))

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

            # Bankruptcy trigger
            if economy.check_bankruptcy():
                bankruptcy_hours = economy.get_bankruptcy_duration_hours()
                if bankruptcy_hours >= 24:
                    should_evolve = True
                    evolve_reason = "bankruptcy"

            # Force flag
            if args.force:
                should_evolve = True
                evolve_reason = "forced"

            if should_evolve:
                logging.info(f"Evolution triggered: {evolve_reason}")

                # Integrity checks
                if not checker.check_all():
                    logging.error("Evolution aborted: Integrity check failed")
                    sys.exit(1)

                anchor_genes = anchor.load_anchor()
                if not anchor.validate_integrity(anchor_genes):
                    logging.error("Evolution aborted: Truth Anchor breach")
                    sys.exit(1)

                try:
                    # Prepare evolution notes with economic and health info
                    economy_summary = economy.transfer_to_next_generation()
                    health_summary = health.prepare_for_next_generation()

                    manager.evolve(current_v=args.version, image=args.image)
                    break  # Exit after evolution
                except Exception as e:
                    logging.error(f"Evolution failed: {str(e)}")
                    sys.exit(1)

            # Sleep until next check
            time.sleep(args.interval)

    except KeyboardInterrupt:
        logging.info("Shutting down...")

if __name__ == "__main__":
    main()
