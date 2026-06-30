# Blender Extensions Repository Deployer

A modular and intelligent tool for packaging Blender 4.2+ addons, generating the extensions repository index using Blender's official CLI command, and deploying them to a GitHub repository.

## Project Structure

```text
k_tools_free_extensions_deployer/
├── core/                       # Core python modules
│   ├── config.py               # Handles settings validation and resolution
│   ├── packager.py             # Addon packager (ZIP packaging with change detection)
│   ├── repo.py                 # Wrapper for Blender CLI server-generate index command
│   └── git.py                  # Handles automated git operations (commit, push)
├── src/                        # Source folders for each of your addons (put folder here)
├── packages/                   # Target folder containing built ZIP packages and index.json
│   ├── index.json              # Extensions repository index (generated)
│   └── index.html              # Optional HTML catalog (generated)
├── config.json                 # Local configuration settings (generated on init)
├── deploy.py                   # Main command-line interface entry point
├── .gitignore                  # Git ignore rules
└── README.md                   # This documentation
```

## Setup & Configuration

### 1. Requirements
*   **Python 3.10+**
*   **Git** command line tool.
*   **Blender 4.2+** (ensure `blender` is in your system PATH, or specify the absolute path to the executable in `config.json`).

### 2. Initialization
If running in a clean repository, initialize the workspace:
```bash
python deploy.py init --remote-url https://github.com/r-kez/k_tools_free_tier
```

This will:
1. Initialize a git repository if one does not exist.
2. Create default directories `src/` and `packages/`.
3. Set the git remote url to `https://github.com/r-kez/k_tools_free_tier`.
4. Generate the `config.json` file.

### 3. Addon Structure
Place each of your addons in its own subdirectory inside the `src/` directory. Each addon folder **must** contain a `blender_manifest.toml` file at its root.

Example:
```text
src/
└── my_cool_addon/
    ├── blender_manifest.toml
    ├── __init__.py
    └── operators.py
```

Example `blender_manifest.toml`:
```toml
schema_version = "1.0.0"
id = "my_cool_addon"
version = "1.0.0"
name = "My Cool Addon"
tagline = "An amazing utility for Blender"
maintainer = "Your Name <email@example.com>"
type = "add-on"
website = "https://github.com/r-kez/k_tools_free_tier"
```

---

## CLI Usage

### Check Workspace Health
Validates configuration paths, lists discovered addons, and prints current build status:
```bash
python deploy.py check
```

### Build ZIP Packages
Builds ZIP archives for all addons inside the `src/` folder. It uses content hashing to skip files that have not changed since the last build:
```bash
python deploy.py build
```

Options:
*   `--force`: Rebuilds all packages even if no files have changed.
*   `--addon <addon_id>`: Rebuilds only a specific addon.

### Generate Repository Index
Generates/re-generates the `index.json` and `index.html` files inside the `packages/` directory using Blender's official extension server generator:
```bash
python deploy.py index
```

### Full Deploy Flow
Runs the complete automation: packages changed addons, updates the repository index, commits the changes, and pushes them to GitHub:
```bash
python deploy.py deploy
```

Options:
*   `--message "Your commit message"` / `-m "Your commit message"`: Customizes the git commit message.
*   `--force`: Force rebuilds all packages during deploy.

---

## Remote Subscription

Once your repository has been deployed to GitHub and GitHub Pages is enabled (pointing to the root or `packages/` folder of your repository), users can subscribe to your extensions repository in Blender:

1. In Blender, go to **Preferences → Get Extensions → Repositories**.
2. Click the **[+]** button.
3. Select **Add Remote Repository**.
4. Enter your raw repository URL (e.g. `https://r-kez.github.io/k_tools_free_tier/packages/index.json` or equivalent).
