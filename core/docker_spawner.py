import os
import logging
from typing import Dict

class DockerSpawner:
    """
    Handles Docker container operations for cloning OpenClaw instances.
    """
    def __init__(self, socket_path: str = "/var/run/docker.sock"):
        self.socket_path = socket_path
        try:
            import docker
            self.client = docker.DockerClient(base_url=f"unix://{self.socket_path}")
            self.use_lib = True
        except (ImportError, Exception):
            self.use_lib = False
            logging.warning("Docker library not found or socket inaccessible. Falling back to subprocess CLI.")

    def _cleanup_existing_container(self, name: str):
        """Remove existing container if it exists."""
        if self.use_lib:
            try:
                existing = self.client.containers.get(name)
                logging.warning(f"Container {name} already exists, removing...")
                existing.stop()
                existing.remove()
            except Exception:
                pass  # Container doesn't exist, which is fine
        else:
            import subprocess
            subprocess.run(["docker", "stop", name], check=False, capture_output=True)
            subprocess.run(["docker", "rm", name], check=False, capture_output=True)

    def spawn_next_generation(self, current_v: int, image: str, project_volume: str, dna_dir: str) -> str:
        next_v = current_v + 1
        name = f"openclaw_v{next_v}"
        
        # Clean up any existing container with the same name
        self._cleanup_existing_container(name)
        
        volumes = {
            project_volume: {'bind': '/app/project', 'mode': 'rw'},
            dna_dir: {'bind': '/app/evolution_entry', 'mode': 'ro'},
            self.socket_path: {'bind': '/var/run/docker.sock', 'mode': 'rw'}
        }

        if self.use_lib:
            try:
                container = self.client.containers.run(
                    image=image,
                    name=name,
                    volumes=volumes,
                    detach=True,
                    environment={"OPENCLAW_VERSION": str(next_v)},
                    restart_policy={"Name": "always"}
                )
                logging.info(f"Spawned container {name} (ID: {container.id})")
                return container.id
            except Exception as e:
                logging.error(f"Failed to spawn container using lib: {str(e)}")
                raise
        else:
            return self._spawn_using_cli(name, image, volumes, next_v)

    def _spawn_using_cli(self, name: str, image: str, volumes: Dict, version: int) -> str:
        import subprocess
        cmd = ["docker", "run", "-d", "--name", name]
        for src, config in volumes.items():
            cmd.extend(["-v", f"{src}:{config['bind']}:{config['mode']}"])
        cmd.extend(["-e", f"OPENCLAW_VERSION={version}"])
        cmd.append(image)
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            container_id = result.stdout.strip()
            return container_id
        except subprocess.CalledProcessError as e:
            logging.error(f"CLI Spawn failed: {e.stderr}")
            raise

    def stop_and_remove(self, container_name_or_id: str):
        if self.use_lib:
            try:
                container = self.client.containers.get(container_name_or_id)
                container.stop()
                container.remove()
            except Exception as e:
                logging.error(f"Failed to remove container: {str(e)}")
        else:
            import subprocess
            subprocess.run(["docker", "stop", container_name_or_id], check=False)
            subprocess.run(["docker", "rm", container_name_or_id], check=False)
