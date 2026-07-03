import os
import json
import shutil
import sys

DEFAULT_CONFIG = {
    "blender_path": "blender",
    "addons_dir": "./src",
    "packages_dir": "./packages",
    "generate_html": True,
    "git": {
        "auto_push": True,
        "remote": "origin",
        "branch": "main",
        "commit_message": "Deploy: Update extensions repository"
    }
}

class ConfigManager:
    def __init__(self, root_dir=None):
        if root_dir is None:
            # Use directory of the entry-point script
            self.root_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
        else:
            self.root_dir = os.path.abspath(root_dir)
            
        self.config_path = os.path.join(self.root_dir, "config.json")
        self.config = DEFAULT_CONFIG.copy()
        
    def load(self):
        """Loads config.json from disk, merging with defaults."""
        if not os.path.exists(self.config_path):
            self.save()
            return self.config
            
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                # Initialize self.config with a copy of defaults
                self.config = DEFAULT_CONFIG.copy()
                # Merge all loaded keys
                for key, val in loaded.items():
                    if key in self.config and isinstance(self.config[key], dict) and isinstance(val, dict):
                        self.config[key] = {**self.config[key], **val}
                    else:
                        self.config[key] = val
        except Exception as e:
            print(f"Error loading configuration: {e}", file=sys.stderr)
            
        return self.config
        
    def save(self):
        """Saves current configuration to disk."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving configuration: {e}", file=sys.stderr)
            
    def get_absolute_path(self, path_str):
        """Resolves path relative to the workspace root if it is relative."""
        if os.path.isabs(path_str):
            return path_str
        return os.path.abspath(os.path.join(self.root_dir, path_str))

    def find_local_blender(self):
        """Tries to locate the latest Blender installation in standard Windows paths."""
        if sys.platform != "win32":
            return None
            
        base_dir = r"C:\Program Files\Blender Foundation"
        if not os.path.exists(base_dir):
            return None
            
        try:
            import re
            versions = []
            for name in os.listdir(base_dir):
                path = os.path.join(base_dir, name)
                if not os.path.isdir(path):
                    continue
                # Try to extract version number, e.g. "Blender 4.2" -> 4.2
                match = re.match(r"Blender\s+(\d+\.\d+)", name)
                if match:
                    try:
                        version_num = float(match.group(1))
                        exe_path = os.path.join(path, "blender.exe")
                        if os.path.exists(exe_path):
                            versions.append((version_num, exe_path))
                    except ValueError:
                        pass
            if versions:
                # Sort by version descending and return the path of the latest
                versions.sort(key=lambda x: x[0], reverse=True)
                return versions[0][1]
        except Exception:
            pass
        return None

    def get_blender_path(self):
        """Returns the configured blender path or auto-detects standard local installations."""
        path_val = self.config.get("blender_path", "blender")
        if path_val != "blender":
            return self.get_absolute_path(path_val)
            
        # Check system PATH first
        if shutil.which("blender"):
            return "blender"
            
        # Try auto-detect on Windows
        detected = self.find_local_blender()
        if detected:
            return detected
            
        return "blender"
        
    def validate(self):
        """Validates configuration paths and returns issues found."""
        issues = []
        
        # Verify Blender executable
        blender_path = self.get_blender_path()
        if blender_path == "blender" and not shutil.which("blender"):
            issues.append(
                "Blender executable 'blender' not found in system PATH. "
                "Please specify an absolute path in config.json."
            )
        elif blender_path != "blender" and not os.path.exists(blender_path):
            issues.append(f"Blender executable not found at: {blender_path}")
            
        # Verify directories
        addons_dir = self.get_absolute_path(self.config.get("addons_dir", "./src"))
        if not os.path.exists(addons_dir):
            issues.append(f"Addons source directory does not exist: {addons_dir}")
            
        packages_dir = self.get_absolute_path(self.config.get("packages_dir", "./packages"))
        if not os.path.exists(packages_dir):
            try:
                os.makedirs(packages_dir, exist_ok=True)
            except Exception as e:
                issues.append(f"Failed to create packages directory {packages_dir}: {e}")
                
        return issues
