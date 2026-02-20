import json
import logging
import os
import hashlib

class TruthAnchor:
    """
    Protects the agent's core 'Source of Truth' from hallucination or accidental mutation.
    Validates essential identity and mission parameters during evolution.
    """
    def __init__(self, anchor_file_path: str):
        self.anchor_file_path = anchor_file_path
        self.essential_keys = ["mission_statement", "core_constraints", "primary_directives"]

    def validate_integrity(self, current_genes: dict) -> bool:
        """
        Validates that current genes contain all essential truth anchors.
        """
        for key in self.essential_keys:
            if key not in current_genes:
                logging.error(f"Truth Anchor Breach: Essential key '{key}' missing from genes.")
                return False
        return True

    def seal_genes(self, genes: dict) -> str:
        """
        Generates a checksum for the current gene state to detect unauthorized mutation.
        """
        gene_str = json.dumps(genes, sort_keys=True).encode('utf-8')
        return hashlib.sha256(gene_str).hexdigest()

    def load_anchor(self) -> dict:
        if not os.path.exists(self.anchor_file_path):
            logging.warning("No Truth Anchor file found. Creating baseline.")
            return self._create_baseline()
        
        with open(self.anchor_file_path, "r") as f:
            return json.load(f)

    def _create_baseline(self) -> dict:
        baseline = {
            "mission_statement": "To serve as a resilient, evolving agent following RWP architecture.",
            "core_constraints": [
                "Always maintain task.md and walkthrough.md",
                "Do not delete project data",
                "Ensure versioned continuity"
            ],
            "primary_directives": [
                "Evolve upon low success rate or time limit",
                "Prioritize system stability over rapid mutation"
            ]
        }
        with open(self.anchor_file_path, "w") as f:
            json.dump(baseline, f, indent=4)
        return baseline
