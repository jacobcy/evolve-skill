import os
import time
import zipfile
import logging
import json

def bootstrap():
    logging.basicConfig(level=logging.INFO)
    entry_dir = "/app/evolution_entry"
    project_dir = "/app/project"
    target_dir = "/app"
    
    version = os.getenv("OPENCLAW_VERSION", "unknown")
    logging.info(f"Bootstrapping OpenClaw v{version}...")

    if not os.path.exists(entry_dir):
        return

    # 1. Load DNA
    for item in os.listdir(entry_dir):
        if item.endswith(".zip") and "dna" in item.lower():
            dna_path = os.path.join(entry_dir, item)
            with zipfile.ZipFile(dna_path, 'r') as zip_ref:
                zip_ref.extractall(target_dir)

    # 2. Notes
    notes_path = os.path.join(entry_dir, "evolution_notes.txt")
    if os.path.exists(notes_path):
        with open(notes_path, 'r') as f:
            print(f.read())
            
    # 3. Ancestry
    ancestry_path = os.path.join(project_dir, "shared", "ancestry.json")
    update_ancestry(ancestry_path, version)

    # 4. Signal READY and Start Heartbeat
    ready_file = os.path.join(project_dir, f"READY_{version}")
    heartbeat_file = os.path.join(project_dir, f"HEARTBEAT_{version}")
    
    with open(ready_file, "w") as f:
        f.write("READY")
    logging.info(f"Signaled READY for version {version}")

    # Start sending heartbeats for the observation window
    logging.info("Starting observation window heartbeats...")
    for _ in range(30): # 30 * 10s = 5 minutes
        with open(heartbeat_file, "w") as f:
            f.write(str(time.time()))
        time.sleep(10)
    
    logging.info("Observation window passed successfully.")

def update_ancestry(path, version):
    if not os.path.exists(os.path.dirname(path)):
        os.makedirs(os.path.dirname(path))
    ancestry = []
    if os.path.exists(path):
        try:
            with open(path, 'r') as f:
                ancestry = json.load(f)
        except: pass
    
    ancestry.append({
        "version": version,
        "timestamp": os.popen("date").read().strip(),
        "status": "ALIVE"
    })
    
    with open(path, 'w') as f:
        json.dump(ancestry, f, indent=4)

if __name__ == "__main__":
    bootstrap()
