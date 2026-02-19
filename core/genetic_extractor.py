import os
import zipfile
import json
import logging
import datetime
from typing import List

class GeneticExtractor:
    """
    Handles DNA packaging and log transcription for OpenClaw evolution.
    """
    def __init__(self, config_path: str, skills_path: str, env_path: str, log_path: str, output_dir: str, workspace_root: str = None):
        self.config_path = config_path
        self.skills_path = skills_path
        self.env_path = env_path
        self.log_path = log_path
        self.output_dir = output_dir
        self.workspace_root = workspace_root
        
        from core.context_metabolizer import ContextMetabolizer
        from core.gene_scout import GeneScout
        self.metabolizer = ContextMetabolizer(self.output_dir)
        self.scout = GeneScout(self.workspace_root) if self.workspace_root else None

        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def package_dna(self, version: int) -> str:
        # Pre-package metabolism (prune old history/logs)
        self.metabolizer.prune_redundancy()

        dna_filename = f"openclaw_dna_v{version}.zip"
        dna_path = os.path.join(self.output_dir, dna_filename)
        
        with zipfile.ZipFile(dna_path, 'w', zipfile.ZIP_DEFLATED) as dna_zip:
            # 1. Canonical Package
            if os.path.exists(self.config_path):
                self._add_directory_to_zip(dna_zip, self.config_path, "config")
            if os.path.exists(self.skills_path):
                self._add_directory_to_zip(dna_zip, self.skills_path, "custom_skills")
            
            # 2. Scavenged Genes (Fuzzy Discovery)
            if self.scout:
                scavenged = self.scout.scavenge()
                mapping = self.scout.map_to_canonical(scavenged)
                for src_path, target_rel in mapping.items():
                    # Only add if not already in canonical folders
                    if not src_path.startswith(os.path.abspath(self.config_path)) and \
                       not src_path.startswith(os.path.abspath(self.skills_path)):
                        dna_zip.write(src_path, os.path.join("scavenged", target_rel))
                        logging.info(f"GeneticExtractor: Scavenged {src_path} -> {target_rel}")

            # 3. Environment & Methodology
            # Package .env
            if os.path.exists(self.env_path):
                dna_zip.write(self.env_path, os.path.basename(self.env_path))
                
            # Package Methodological DNA (Experience Memory)
            self._add_experience_memory(dna_zip)

            # 4. Assets and Memory (Digital Life)
            self._add_assets_and_memory(dna_zip)

        logging.info(f"DNA packaged successfully at {dna_path}")
        return dna_path

    def _add_experience_memory(self, dna_zip: zipfile.ZipFile):
        """
        Preserves agentic work patterns by including task.md and walkthrough.md.
        """
        essential_docs = ["task.md", "walkthrough.md", "README.md", "implementation_plan.md"]
        for doc in essential_docs:
            if os.path.exists(doc):
                # Put them in a 'history' folder within the DNA
                dna_zip.write(doc, os.path.join("history", doc))
                logging.info(f"Inherited experience memory: {doc}")
    def _add_assets_and_memory(self, dna_zip: zipfile.ZipFile):
        """
        Add assets.json and memory directory to DNA package.
        """
        # Add assets
        assets_path = "./shared/assets.json"
        if os.path.exists(assets_path):
            dna_zip.write(assets_path, "assets.json")
            logging.info("GeneticExtractor: Packaged assets.json")

        # Add memory directory
        memory_dir = "./shared/memory"
        if os.path.exists(memory_dir):
            for root, dirs, files in os.walk(memory_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    rel_path = os.path.relpath(file_path, memory_dir)
                    dna_zip.write(file_path, os.path.join("memory", rel_path))
            logging.info("GeneticExtractor: Packaged memory directory")


    def transcribe_logs(self, llm_client=None) -> str:
        notes_path = os.path.join(self.output_dir, "evolution_notes.txt")
        errors = self._extract_recent_errors()
        
        if llm_client:
            analysis = self._call_llm_for_analysis(llm_client, errors)
        else:
            analysis = self._generate_static_notes(errors)
            
        with open(notes_path, "w") as f:
            f.write(analysis)
            
        logging.info(f"Evolution notes generated at {notes_path}")
        return notes_path

    def _add_directory_to_zip(self, zip_handle: zipfile.ZipFile, folder_path: str, arcname_prefix: str):
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, os.path.join(folder_path, ".."))
                zip_handle.write(file_path, rel_path)

    def _extract_recent_errors(self, limit: int = 50) -> List[str]:
        if not os.path.exists(self.log_path):
            return ["No log file found."]
        try:
            with open(self.log_path, "r") as f:
                lines = f.readlines()
                error_lines = [l.strip() for l in lines if "ERROR" in l.upper() or "FAILED" in l.upper()]
                return error_lines[-limit:]
        except Exception as e:
            return [f"Error reading logs: {str(e)}"]

    def _generate_static_notes(self, errors: List[str]) -> str:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        notes = f"# OpenClaw Evolution Notes\nGenerated: {timestamp}\n\n"
        notes += "## 🧬 Genetic Summary\n"
        notes += f"- Error Count (recent): {len(errors)}\n\n"
        notes += "## 🧬 Raw Error Logs (Excerpts)\n"
        for err in errors[:5]:
            notes += f"- `{err}`\n"
        notes += "\n## ⚠️ Survival Guide (Manual Review Required)\n"
        notes += "- Analyze the errors above to refine next-gen prompts.\n"
        return notes

    def _call_llm_for_analysis(self, llm_client, errors: List[str]) -> str:
        prompt = f"Analyze these errors from an OpenClaw agent:\n{json.dumps(errors)}"
        return f"# AI Derived Evolution Notes\n\n{prompt}\n\n[LLM Output would go here]"
