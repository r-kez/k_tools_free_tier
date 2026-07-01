import subprocess
import os
import sys
import json
import datetime

class RepositoryGenerator:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.config = config_manager.config
        self.packages_dir = config_manager.get_absolute_path(self.config["packages_dir"])
        self.blender_path = config_manager.get_blender_path()
        self.generate_html = self.config.get("generate_html", True)

    def _generate_beautiful_html(self, data, repo_url):
        """Generates a stunning, modern portfolio-like dashboard matching gyeol.studio aesthetics."""
        cards_html = []
        for item in data.get("data", []):
            ext_id = item.get("id", "")
            ext_name = item.get("name", "")
            version = item.get("version", "")
            tagline = item.get("tagline", "")
            tags = item.get("tags", [])
            blender_min = item.get("blender_version_min", "4.2.0")
            website = item.get("website", "#")
            archive_url = item.get("archive_url", "")
            size_bytes = item.get("archive_size", 0)
            
            # Format size
            if size_bytes >= 1024 * 1024:
                size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
            else:
                size_str = f"{size_bytes / 1024:.1f} KB"
                
            # Create tag list HTML
            tags_html = "".join([f'<span class="tag">{t}</span>' for t in tags])
            
            # Form query param link for Blender 4.2+ standard downloading
            download_url = f"{archive_url}?repository=.%2Findex.json&blender_version_min={blender_min}"
            
            card = f"""
      <div class="extension-card">
        <div class="card-header">
          <div class="card-tags">
            {tags_html}
          </div>
          <h3 class="card-title">{ext_name}</h3>
          <div class="card-version">v{version} &bull; {size_str}</div>
        </div>
        <p class="card-description">{tagline}</p>
        <div class="card-meta">
          <div class="compatibility">Blender <strong>{blender_min}+</strong></div>
          <div class="card-actions">
            <a href="{website}" target="_blank" class="btn-website" title="Visit Website">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                <polyline points="15 3 21 3 21 9"></polyline>
                <line x1="10" y1="14" x2="21" y2="3"></line>
              </svg>
            </a>
            <a href="{download_url}" class="btn-download">
              Download
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="7 10 12 15 17 10"></polyline>
                <line x1="12" y1="15" x2="12" y2="3"></line>
              </svg>
            </a>
          </div>
        </div>
      </div>"""
            cards_html.append(card)
            
        cards_grid_html = "\n".join(cards_html)
        current_year = datetime.datetime.now().year
        
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>K-Tools Extensions Repository</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@200;300;400;500;600&family=JetBrains+Mono:wght@300;400&display=swap" rel="stylesheet">
  <style>
    :root {{
      --color-bg: #09090b;
      --color-card-bg: rgba(24, 24, 27, 0.4);
      --color-border: rgba(63, 63, 70, 0.4);
      --color-border-hover: rgba(161, 161, 170, 0.6);
      --color-text-primary: #ffffff;
      --color-text-secondary: #a1a1aa;
      --color-text-tertiary: #71717a;
      --color-accent: #f97316;
      --font-sans: 'Outfit', sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }}
    
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}

    body {{
      background-color: var(--color-bg);
      color: var(--color-text-secondary);
      font-family: var(--font-sans);
      padding: 6rem 2rem;
      min-height: 100vh;
      line-height: 1.5;
      display: flex;
      flex-direction: column;
      align-items: center;
      overflow-x: hidden;
    }}

    .container {{
      max-width: 1200px;
      width: 100%;
      display: flex;
      flex-direction: column;
      gap: 3rem;
    }}

    /* Header */
    header {{
      display: flex;
      flex-direction: column;
      gap: 1rem;
      align-items: flex-start;
      border-bottom: 1px solid var(--color-border);
      padding-bottom: 2.5rem;
    }}

    .subtitle {{
      font-size: 0.75rem;
      letter-spacing: 0.3em;
      text-transform: uppercase;
      color: var(--color-text-tertiary);
      font-weight: 600;
    }}

    h1 {{
      font-size: clamp(2rem, 5vw, 3.5rem);
      font-weight: 200;
      color: var(--color-text-primary);
      letter-spacing: -0.03em;
      line-height: 1.1;
    }}

    .installer-container {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 2rem;
      width: 100%;
    }}

    @media (min-width: 768px) {{
      .installer-container {{
        grid-template-columns: 1.5fr 1fr;
      }}
    }}

    .repo-description {{
      font-size: 1.05rem;
      font-weight: 300;
      color: var(--color-text-secondary);
      max-width: 600px;
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}

    /* Clipboard component */
    .repo-installer {{
      background: rgba(255, 255, 255, 0.015);
      border: 1px solid var(--color-border);
      border-radius: 16px;
      padding: 2rem;
      display: flex;
      flex-direction: column;
      gap: 1rem;
      backdrop-filter: blur(8px);
    }}

    .repo-installer-title {{
      font-size: 0.7rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      font-weight: 600;
      color: var(--color-text-primary);
    }}

    .repo-input-wrapper {{
      display: flex;
      background: rgba(9, 9, 11, 0.8);
      border: 1px solid var(--color-border);
      border-radius: 9999px;
      overflow: hidden;
      align-items: center;
      padding: 0.25rem;
      transition: border-color 0.3s ease;
    }}

    .repo-input-wrapper:focus-within {{
      border-color: var(--color-text-secondary);
    }}

    .repo-input-wrapper input {{
      background: transparent;
      border: none;
      color: var(--color-text-primary);
      font-family: var(--font-mono);
      font-size: 0.825rem;
      padding: 0.75rem 1.25rem;
      flex-grow: 1;
      outline: none;
      width: 100%;
    }}

    .copy-btn {{
      background: white;
      border: none;
      color: #09090b;
      font-family: var(--font-sans);
      font-size: 0.65rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      font-weight: 600;
      padding: 0.75rem 1.5rem;
      border-radius: 9999px;
      cursor: pointer;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }}

    .copy-btn:hover {{
      background: var(--color-text-secondary);
      transform: scale(1.02);
    }}

    .copy-btn.copied {{
      background: #22c55e;
      color: white;
    }}

    /* Selective Focus Grid */
    .extensions-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
      gap: 1.5rem;
      width: 100%;
    }}

    /* Focus Group effect - Desktop only */
    @media (min-width: 1024px) {{
      .extensions-grid:has(.extension-card:hover) .extension-card:not(:hover) {{
        filter: blur(2px);
        opacity: 0.45;
      }}
    }}

    .extension-card {{
      background: var(--color-card-bg);
      border: 1px solid var(--color-border);
      border-radius: 16px;
      padding: 2.25rem;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 1.5rem;
      transition: all 0.6s cubic-bezier(0.16, 1, 0.3, 1);
      backdrop-filter: blur(12px);
    }}

    .extension-card:hover {{
      border-color: var(--color-border-hover);
      transform: translateY(-4px);
      background: rgba(255, 255, 255, 0.015);
    }}

    .card-header {{
      display: flex;
      flex-direction: column;
      gap: 0.75rem;
    }}

    .card-tags {{
      display: flex;
      gap: 0.5rem;
      flex-wrap: wrap;
    }}

    .tag {{
      font-size: 0.6rem;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      font-weight: 600;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.06);
      padding: 0.3rem 0.75rem;
      border-radius: 9999px;
      color: var(--color-text-secondary);
    }}

    .card-title {{
      font-size: 1.35rem;
      font-weight: 300;
      color: var(--color-text-primary);
      letter-spacing: -0.01em;
    }}

    .card-version {{
      font-family: var(--font-mono);
      font-size: 0.725rem;
      color: var(--color-text-tertiary);
    }}

    .card-description {{
      font-size: 0.925rem;
      font-weight: 300;
      color: var(--color-text-secondary);
      min-height: 4.5rem;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
      line-height: 1.6;
    }}

    .card-meta {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-top: 1px solid rgba(255, 255, 255, 0.06);
      padding-top: 1.25rem;
      font-size: 0.75rem;
    }}

    .compatibility {{
      color: var(--color-text-tertiary);
      letter-spacing: 0.05em;
      text-transform: uppercase;
      font-size: 0.65rem;
    }}

    .compatibility strong {{
      color: var(--color-text-secondary);
      font-weight: 600;
    }}

    .card-actions {{
      display: flex;
      gap: 0.75rem;
      align-items: center;
    }}

    .btn-download {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
      background-color: white;
      color: #09090b;
      padding: 0.75rem 1.5rem;
      border-radius: 9999px;
      font-size: 0.625rem;
      text-transform: uppercase;
      letter-spacing: 0.2em;
      font-weight: 600;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      border: 1px solid white;
      text-decoration: none;
    }}

    .btn-download:hover {{
      background-color: #09090b;
      color: white;
      box-shadow: 0 0 20px rgba(255, 255, 255, 0.15);
      transform: scale(1.03);
    }}

    .btn-website {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      background-color: rgba(255, 255, 255, 0.03);
      color: white;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.1);
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      text-decoration: none;
      width: 38px;
      height: 38px;
    }}

    .btn-website:hover {{
      background-color: rgba(255, 255, 255, 0.08);
      border-color: rgba(255, 255, 255, 0.2);
      transform: scale(1.05);
    }}

    footer {{
      border-top: 1px solid var(--color-border);
      padding-top: 2rem;
      margin-top: 6rem;
      display: flex;
      flex-direction: column;
      gap: 1rem;
      align-items: center;
      font-size: 0.75rem;
      color: var(--color-text-tertiary);
      width: 100%;
    }}

    @media (min-width: 768px) {{
      footer {{
        flex-direction: row;
        justify-content: space-between;
      }}
    }}

    footer a {{
      color: var(--color-text-secondary);
      text-decoration: none;
      transition: color 0.2s ease;
    }}

    footer a:hover {{
      color: white;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <span class="subtitle">Extensions Repository</span>
      <h1>K-Tools Free Extensions</h1>
      <div class="installer-container">
        <div class="repo-description">
          <p>Welcome to the official repository for K-Tools free Blender extensions. You can configure Blender to sync and install these addons automatically.</p>
          <p>To use this repository in Blender, copy the URL on the right and add it to <strong>Blender Preferences > Get Extensions > Repository (+)</strong>.</p>
        </div>
        <div class="repo-installer">
          <span class="repo-installer-title">Blender Repository URL</span>
          <div class="repo-input-wrapper">
            <input type="text" id="repoUrl" value="{repo_url}" readonly>
            <button class="copy-btn" onclick="copyRepoUrl()">Copy</button>
          </div>
        </div>
      </div>
    </header>

    <main class="extensions-grid">
      {cards_grid_html}
    </main>

    <footer>
      <span>&copy; {current_year} Robert Kezives. All rights reserved.</span>
      <span>Built with Blender Extension Platform &bull; <a href="https://github.com/r-kez/k_tools_free_tier" target="_blank">View GitHub Repo</a></span>
    </footer>
  </div>

  <script>
    function copyRepoUrl() {{
      const copyText = document.getElementById("repoUrl");
      copyText.select();
      copyText.setSelectionRange(0, 99999);
      navigator.clipboard.writeText(copyText.value);
      
      const copyBtn = document.querySelector(".copy-btn");
      copyBtn.innerText = "Copied!";
      copyBtn.classList.add("copied");
      
      setTimeout(() => {{
        copyBtn.innerText = "Copy";
        copyBtn.classList.remove("copied");
      }}, 2000);
    }}
  </script>
</body>
</html>"""

    def generate_index(self):
        """Runs the Blender CLI command to generate/update the extensions repository index, supporting nested zip folders."""
        if not os.path.exists(self.packages_dir):
            return False, f"Packages directory does not exist: {self.packages_dir}"
            
        import shutil
        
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
                # Resolve Repository URL
                repo_url = "https://r-kez.github.io/k_tools_free_tier/packages/index.json"
                try:
                    from core.git import GitClient
                    git_client = GitClient(self.config_manager)
                    if git_client.is_git_repository():
                        res = git_client._run_git(["remote", "get-url", git_client.remote])
                        if res.returncode == 0:
                            remote_url = res.stdout.strip()
                            import re
                            match = re.search(r'github\.com[:/]([^/]+)/([^.]+)(?:\.git)?', remote_url)
                            if match:
                                user = match.group(1)
                                repo = match.group(2)
                                repo_url = f"https://{user}.github.io/{repo}/packages/index.json"
                except Exception:
                    pass

                beautiful_html = self._generate_beautiful_html(data, repo_url)
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(beautiful_html)
            except Exception as e:
                print(f"Warning: Failed to post-process index.html: {e}", file=sys.stderr)
                
        return True, f"Repository index successfully generated at: {index_path} (nested subfolders configured)"
