import subprocess
import os
import sys

class RepositoryGenerator:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.config = config_manager.config
        self.packages_dir = config_manager.get_absolute_path(self.config["packages_dir"])
        self.blender_path = self.config.get("blender_path", "blender")
        self.generate_html = self.config.get("generate_html", True)

    def generate_index(self):
        """Runs the Blender CLI command to generate/update the extensions repository index."""
        if not os.path.exists(self.packages_dir):
            return False, f"Packages directory does not exist: {self.packages_dir}"
            
        # Build command
        # Syntax: blender --command extension server-generate --repo-dir=<dir> [--html]
        cmd = [
            self.blender_path,
            "--command",
            "extension",
            "server-generate",
            f"--repo-dir={self.packages_dir}"
        ]
        
        if self.generate_html:
            cmd.append("--html")
            
        # Resolve blender executable relative to root if needed
        if self.blender_path != "blender" and not os.path.isabs(self.blender_path):
            cmd[0] = self.config_manager.get_absolute_path(self.blender_path)
            
        print(f"Generating repository index via: {' '.join(cmd)}")
        
        try:
            # Run the command
            # Using shell=True on Windows can sometimes help resolve commands,
            # but list-based execution is generally safer unless path expansion is needed.
            # We run it directly first.
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode == 0:
                # We need to verify that index.json was actually created
                index_path = os.path.join(self.packages_dir, "index.json")
                if os.path.exists(index_path):
                    # Blender creates index.json inside the --repo-dir.
                    # Wait, is the index.json created inside --repo-dir? Yes, in the --repo-dir directory!
                    # Let's verify.
                    return True, f"Repository index successfully generated at: {index_path}"
                else:
                    return False, "Blender completed successfully, but index.json was not found."
            else:
                return False, f"Blender CLI failed with code {result.returncode}.\nStderr: {result.stderr}\nStdout: {result.stdout}"
                
        except FileNotFoundError:
            return False, (
                f"Blender executable could not be executed at '{cmd[0]}'. "
                "Ensure it is in your system PATH or configure the absolute path in config.json."
            )
        except Exception as e:
            return False, f"Unexpected error running Blender CLI: {e}"
