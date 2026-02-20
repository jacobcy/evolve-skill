import os
import logging
import glob
from typing import List

class ContextMetabolizer:
    """
    Implements 'Context Metabolism' - pruning redundant history and optimizing DNA weight.
    """
    def __init__(self, data_dir: str):
        self.data_dir = data_dir

    def prune_redundancy(self, max_history_items: int = 5):
        """
        Cleans up old DNA packages, logs, and transient history files.
        """
        logging.info("Metabolizing context: Pruning redundant history...")
        
        # 1. Prune old DNA zips
        dna_zips = sorted(glob.glob(os.path.join(self.data_dir, "openclaw_dna_v*.zip")))
        if len(dna_zips) > max_history_items:
            for old_dna in dna_zips[:-max_history_items]:
                try:
                    os.remove(old_dna)
                    logging.info(f"Metabolized old DNA: {os.path.basename(old_dna)}")
                except Exception as e:
                    logging.error(f"Failed to prune {old_dna}: {str(e)}")

        # 2. Prune old evolution notes
        # (If they were versioned, we'd prune here. Currently they are replaced.)
        
        # 3. Log Rotation (Simplified)
        log_path = "./logs/error.log"
        if os.path.exists(log_path):
            size_mb = os.path.getsize(log_path) / (1024 * 1024)
            if size_mb > 10: # Prune if > 10MB
                logging.info("Log file exceeded threshold. Metabolizing logs...")
                # Keep only last 1000 lines
                with open(log_path, 'r') as f:
                    lines = f.readlines()
                with open(log_path, 'w') as f:
                    f.writelines(lines[-1000:])

    def extract_wisdom(self, evolution_notes: str) -> str:
        """
        Placeholder for logic that aggregates multiple generations of notes 
        into a persistent 'Wisdom' file (long-term memory).
        """
        # Future implementation: LLM call to summarize all evolution_notes.txt 
        # into a core 'wisdom.md'
        return "Not implemented: Requires LLM summarization of generational history."
