import subprocess
import os
import sys

class RepositoryGenerator:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.config = config_manager.config
        self.packages_dir = config_manager.get_absolute_path(self.config["packages_dir"])
        self.blender_path = config_manager.get_blender_path()
        self.generate_html = self.config.get("generate_html", True)

    def generate_index(self):
        """Runs the Blender CLI command to generate/update the extensions repository index, supporting nested zip folders."""
        if not os.path.exists(self.packages_dir):
            return False, f"Packages directory does not exist: {self.packages_dir}"
            
        import shutil
        import json
        
        # 1. Scan for all ZIP files in subdirectories and collect mapping of zip_name -> addon_id
        zip_to_id = {}
        for root, dirs, files in os.walk(self.packages_dir):
            if root == self.packages_dir:
                continue
            addon_id = os.path.basename(root)
            for file in files:
                if file.endswith(".zip"):
                    zip_to_id[file] = addon_id
                    
        # 2. Copy the zip files to the root of packages_dir temporarily
        copied_files = []
        for zip_name, addon_id in zip_to_id.items():
            src_path = os.path.join(self.packages_dir, addon_id, zip_name)
            dest_path = os.path.join(self.packages_dir, zip_name)
            try:
                shutil.copy2(src_path, dest_path)
                copied_files.append(dest_path)
            except Exception as e:
                # Clean up any copied files before failing
                for f in copied_files:
                    try: os.remove(f)
                    except: pass
                return False, f"Failed to temporarily copy {zip_name} to root: {e}"
                
        # 3. Build and run Blender server-generate command
        cmd = [
            self.blender_path,
            "--command",
            "extension",
            "server-generate",
            f"--repo-dir={self.packages_dir}"
        ]
        
        if self.generate_html:
            cmd.append("--html")
            
        print(f"Generating repository index via: {' '.join(cmd)}")
        
        blender_success = False
        blender_error = ""
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0:
                blender_success = True
            else:
                blender_error = f"Blender CLI failed with code {result.returncode}.\nStderr: {result.stderr}"
        except FileNotFoundError:
            blender_error = f"Blender executable could not be executed at '{cmd[0]}'."
        except Exception as e:
            blender_error = f"Unexpected error running Blender CLI: {e}"
            
        # 4. Always clean up the temporary root zip files
        for f in copied_files:
            try:
                os.remove(f)
            except Exception as e:
                print(f"Warning: Failed to remove temporary file {f}: {e}", file=sys.stderr)
                
        if not blender_success:
            return False, blender_error
            
        # 5. Post-process the generated index.json
        index_path = os.path.join(self.packages_dir, "index.json")
        if not os.path.exists(index_path):
            return False, "Blender completed successfully, but index.json was not found."
            
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            for item in data.get("data", []):
                ext_id = item.get("id")
                archive_url = item.get("archive_url")
                if ext_id and archive_url:
                    filename = os.path.basename(archive_url)
                    # Point to the subfolder directory
                    item["archive_url"] = f"./{ext_id}/{filename}"
                    
            with open(index_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            return False, f"Failed to post-process index.json: {e}"
            
        # 6. Post-process the generated index.html if it exists
        html_path = os.path.join(self.packages_dir, "index.html")
        if self.generate_html and os.path.exists(html_path):
            try:
                with open(html_path, "r", encoding="utf-8") as f:
                    html_content = f.read()
                    
                for zip_name, addon_id in zip_to_id.items():
                    # Support query parameters by replacing start of link only
                    html_content = html_content.replace(f'href="./{zip_name}', f'href="./{addon_id}/{zip_name}')
                    html_content = html_content.replace(f'href="{zip_name}', f'href="{addon_id}/{zip_name}')
                    
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(html_content)
            except Exception as e:
                print(f"Warning: Failed to post-process index.html: {e}", file=sys.stderr)
                
        return True, f"Repository index successfully generated at: {index_path} (nested subfolders configured)"
