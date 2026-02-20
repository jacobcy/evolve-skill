import os
import glob
import logging
from typing import List, Dict

class GeneScout:
    """
    Scouts for OpenClaw RWP (Role, Workflow, Project) components in messy environments.
    """
    def __init__(self, search_root: str):
        self.search_root = search_root
        self.gene_signatures = {
            "role": ["role_*.md", "role_*.json", "prompts/*.md", "**/prompts/*.md"],
            "skill": ["*_skill.py", "SKILL.md", "**/SKILL.md"],
            "workflow": ["WORKFLOW.md", "workflow.yml", "**/WORKFLOW.md"],
            "project": ["_config.yml", "**/.clinerules", "**/.cursorrules"]
        }

    def scavenge(self) -> Dict[str, List[str]]:
        """
        Performs the fuzzy search and returns a map of discovered genes.
        """
        found_genes = {k: [] for k in self.gene_signatures.keys()}
        
        logging.info(f"GeneScout: Starting scavenger hunt in {self.search_root}...")
        
        for category, patterns in self.gene_signatures.items():
            for pattern in patterns:
                # Use recursive globbing
                search_pattern = os.path.join(self.search_root, pattern)
                matches = glob.glob(search_pattern, recursive=True)
                for match in matches:
                    if os.path.isfile(match):
                        found_genes[category].append(match)
                        logging.info(f"GeneScout: Discovered {category} gene: {match}")
                        
        return found_genes

    def map_to_canonical(self, found_genes: Dict[str, List[str]]) -> Dict[str, str]:
        """
        Maps scattered files to a suggested target location in the new instance.
        """
        mapping = {}
        for category, paths in found_genes.items():
            for path in paths:
                basename = os.path.basename(path)
                if category == "skill":
                    target = os.path.join("custom_skills", basename)
                elif category == "role":
                    target = os.path.join("config/roles", basename)
                elif category == "workflow":
                    target = os.path.join("config/workflows", basename)
                else:
                    target = os.path.join("project/metadata", basename)
                mapping[path] = target
        return mapping
