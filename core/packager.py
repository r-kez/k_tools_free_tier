import os
import re
import zipfile
import hashlib
import json
import sys

IGNORE_PATTERNS = [
    r'__pycache__',
    r'\.pyc$',
    r'\.pyo$',
    r'\.git',
    r'\.svn',
    r'\.DS_Store',
    r'\.bak$',
    r'\.gitignore$',
    r'\.gitattributes$',
    r'\.idea',
    r'\.vscode',
    r'scratch',
]

def should_ignore(path):
    """Checks if a file or directory should be ignored during packaging."""
    parts = path.replace('\\', '/').split('/')
    for part in parts:
        for pattern in IGNORE_PATTERNS:
            if re.search(pattern, part):
                return True
    return False

def parse_manifest(manifest_path):
    """Parses manifest to extract id, version, name, and maintainer without external dependencies."""
    if not os.path.exists(manifest_path):
        return None
        
    content = ""
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        print(f"Failed to read manifest {manifest_path}: {e}", file=sys.stderr)
        return None
        
    id_match = re.search(r'^\s*id\s*=\s*["\']([^"\']+)["\']', content, re.MULTILINE)
    version_match = re.search(r'^\s*version\s*=\s*["\']([^"\']+)["\']', content, re.MULTILINE)
    name_match = re.search(r'^\s*name\s*=\s*["\']([^"\']+)["\']', content, re.MULTILINE)
    maintainer_match = re.search(r'^\s*maintainer\s*=\s*["\']([^"\']+)["\']', content, re.MULTILINE)
    
    return {
        "id": id_match.group(1) if id_match else None,
        "version": version_match.group(1) if version_match else None,
        "name": name_match.group(1) if name_match else None,
        "maintainer": maintainer_match.group(1) if maintainer_match else None
    }

def calculate_folder_hash(folder_path):
    """Calculates an MD5 hash of all non-ignored files in a folder to detect changes."""
    hasher = hashlib.md5()
    
    for root, dirs, files in os.walk(folder_path):
        # Sort to ensure consistent hashing
        dirs.sort()
        files.sort()
        
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, folder_path)
            
            if should_ignore(rel_path):
                continue
                
            # Hash path representation
            hasher.update(rel_path.encode('utf-8'))
            
            # Hash file contents
            try:
                with open(full_path, 'rb') as f:
                    while chunk := f.read(8192):
                        hasher.update(chunk)
            except IOError:
                pass
                
    return hasher.hexdigest()

class AddonPackager:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.config = config_manager.config
        
        self.addons_dir = config_manager.get_absolute_path(self.config["addons_dir"])
        self.packages_dir = config_manager.get_absolute_path(self.config["packages_dir"])
        self.cache_file = os.path.join(self.packages_dir, ".build_cache.json")
        self.cache = self._load_cache()

    def _load_cache(self):
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_cache(self):
        try:
            os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(self.cache, f, indent=4)
        except Exception as e:
            print(f"Failed to save build cache: {e}", file=sys.stderr)

    def scan_addons(self):
        """Scans the addons folder for subdirectories containing manifests, up to depth 2."""
        addons = []
        if not os.path.exists(self.addons_dir):
            return addons
            
        for root, dirs, files in os.walk(self.addons_dir):
            # Calculate current depth relative to addons_dir
            rel_path = os.path.relpath(root, self.addons_dir)
            if rel_path == ".":
                depth = 0
            else:
                depth = len(rel_path.replace('\\', '/').split('/'))
                
            if depth > 2:
                # Do not recurse deeper than 2 levels
                dirs.clear()
                continue
                
            if "blender_manifest.toml" in files:
                manifest_path = os.path.join(root, "blender_manifest.toml")
                manifest = parse_manifest(manifest_path)
                
                if manifest:
                    ext_id = manifest.get("id") or ""
                    ext_name = manifest.get("name") or ""
                    maintainer = manifest.get("maintainer") or ""
                    
                    # 1. Skip if "example" is in id, name, or folder path
                    if "example" in ext_id.lower() or "example" in ext_name.lower() or "example" in root.lower():
                        continue
                        
                    # 2. Skip if maintainer does not contain "Robert Kezives"
                    if "robert kezives" not in maintainer.lower():
                        continue
                        
                    # Get the top-level project folder name under addons_dir
                    parts = rel_path.replace('\\', '/').split('/')
                    project_name = parts[0] if parts and parts[0] != "." else os.path.basename(root)
                    
                    addons.append({
                        "folder_name": os.path.basename(root),
                        "project_name": project_name,
                        "path": root,
                        "manifest_path": manifest_path,
                        "id": ext_id,
                        "version": manifest["version"],
                        "name": ext_name
                    })
                    # Do not recurse inside the matching addon folder
                    dirs.clear()
                    
        return addons

    def pack_addon(self, addon, force=False):
        """Packs a single addon into a ZIP archive if it has changed."""
        addon_id = addon["id"]
        version = addon["version"]
        source_path = addon["path"]
        
        if not addon_id or not version:
            return False, f"Missing id ({addon_id}) or version ({version}) in manifest"
            
        # Standard Blender Extension naming format: add-on-{id}-v{version}.zip (with dashes)
        zip_filename = f"add-on-{addon_id.replace('_', '-')}-v{version}.zip"
        target_zip_dir = os.path.join(self.packages_dir, addon_id)
        target_zip_path = os.path.join(target_zip_dir, zip_filename)
        
        # Copy remaining/previous builds from the addon's project directory
        import shutil
        builds_dirs = [
            os.path.join(os.path.dirname(source_path), "builds"),
            os.path.join(source_path, "builds")
        ]
        
        copied_extra = []
        prefix = f"add-on-{addon_id.replace('_', '-')}-v"
        
        for builds_dir in builds_dirs:
            if os.path.exists(builds_dir) and os.path.isdir(builds_dir):
                for file in os.listdir(builds_dir):
                    if file.startswith(prefix) and file.endswith(".zip"):
                        if file == zip_filename:
                            continue
                        src_file_path = os.path.join(builds_dir, file)
                        dest_file_path = os.path.join(target_zip_dir, file)
                        
                        if not os.path.exists(dest_file_path) or os.path.getsize(src_file_path) != os.path.getsize(dest_file_path):
                            try:
                                os.makedirs(target_zip_dir, exist_ok=True)
                                shutil.copy2(src_file_path, dest_file_path)
                                copied_extra.append(file)
                            except Exception as e:
                                print(f"Warning: Failed to copy extra build {file}: {e}", file=sys.stderr)
                                
        if copied_extra:
            print(f"  [+] Copied {len(copied_extra)} historical build(s) for {addon_id}: {', '.join(copied_extra)}")
        
        # Calculate source directory hash
        current_hash = calculate_folder_hash(source_path)
        
        # Check if rebuild is necessary
        zip_exists = os.path.exists(target_zip_path)
        cached_hash = self.cache.get(addon_id, {}).get("hash")
        cached_version = self.cache.get(addon_id, {}).get("version")
        
        if not force and zip_exists and cached_hash == current_hash and cached_version == version:
            if copied_extra:
                return True, f"Copied {len(copied_extra)} historical build(s), main package up to date"
            return False, "Already up to date (cached)"
            
        print(f"Packaging {addon['name']} ({addon_id}) version {version}...")
        
        try:
            os.makedirs(target_zip_dir, exist_ok=True)
            
            # Pack files inside a subfolder matching the extension ID (Option 2 format)
            with zipfile.ZipFile(target_zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(source_path):
                    for file in files:
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, source_path)
                        
                        if should_ignore(rel_path):
                            continue
                            
                        # All files must be rooted under the extension ID folder
                        archive_name = os.path.join(addon_id, rel_path)
                        zipf.write(full_path, archive_name)
                        
            # Update cache entry
            self.cache[addon_id] = {
                "hash": current_hash,
                "version": version,
                "zip_path": os.path.relpath(target_zip_path, self.packages_dir).replace('\\', '/')
            }
            self._save_cache()
            
            extra_msg = f" (copied {len(copied_extra)} historical build(s))" if copied_extra else ""
            return True, f"Successfully built {zip_filename}{extra_msg}"
            
        except Exception as e:
            return False, f"Failed to build package: {e}"
            
    def pack_all(self, force=False):
        """Packs all discovered addons."""
        addons = self.scan_addons()
        if not addons:
            return {}
            
        results = {}
        for addon in addons:
            built, message = self.pack_addon(addon, force=force)
            results[addon["id"]] = {"built": built, "message": message, "addon": addon}
        return results
