import os
import time
import logging
from core.genetic_extractor import GeneticExtractor
from core.docker_spawner import DockerSpawner

class HandoverManager:
    """
    Orchestrates the evolution cycle and graceful handover.
    """
    def __init__(self, extractor: GeneticExtractor, spawner: DockerSpawner, project_dir: str):
        self.extractor = extractor
        self.spawner = spawner
        self.project_dir = project_dir

    def evolve(self, current_v: int, image: str):
        logging.info(f"--- Evolution Initiated (v{current_v} -> v{current_v+1}) ---")
        
        # 1. Extract DNA
        self.extractor.package_dna(current_v)
        self.extractor.transcribe_logs()
        
        # 2. Spawn Child
        child_id = self.spawner.spawn_next_generation(
            current_v=current_v,
            image=image,
            project_volume=self.project_dir,
            dna_dir=self.extractor.output_dir
        )
        
        # 3. Wait and retirement (Observation Window)
        if self._verify_survival_circuit(current_v):
            logging.info(f"Child v{next_v} survived observation window. Parent retiring.")
            self.spawner.stop_and_remove(f"openclaw_v{current_v}")
        else:
            logging.error(f"Child v{next_v} failed observation window. Rollback initiated.")
            self.spawner.stop_and_remove(f"openclaw_v{next_v}")

    def _verify_survival_circuit(self, current_v: int) -> bool:
        next_v = current_v + 1
        ready_file = os.path.join(self.project_dir, f"READY_{next_v}")
        heartbeat_file = os.path.join(self.project_dir, f"HEARTBEAT_{next_v}")
        
        logging.info(f"Waiting for child v{next_v} to signal READY...")
        timeout = 300
        start = time.time()
        
        child_ready = False
        while time.time() - start < timeout:
            if os.path.exists(ready_file):
                logging.info(f"Child v{next_v} reported READY.")
                os.remove(ready_file)
                child_ready = True
                break
            time.sleep(10)
            
        if not child_ready:
            return False

        # Observation Window (Heartbeat check)
        logging.info(f"Monitoring heartbeat for child v{next_v} (Observation Window)...")
        obs_start = time.time()
        obs_duration = 300 # 5 minutes
        
        while time.time() - obs_start < obs_duration:
            if not os.path.exists(heartbeat_file):
                logging.warning(f"Heartbeat missing for child v{next_v}!")
                return False
            
            # Check if heartbeat is fresh
            with open(heartbeat_file, 'r') as f:
                last_beat = float(f.read().strip())
                if time.time() - last_beat > 30: # Missing beat for > 30s
                    logging.warning(f"Heartbeat stale for child v{next_v}.")
                    return False
            
            time.sleep(10)
            
        logging.info(f"Child v{next_v} passed survival circuit.")
        if os.path.exists(heartbeat_file):
            os.remove(heartbeat_file)
        return True
