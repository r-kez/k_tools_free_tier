#!/usr/bin/env python3
import os
import sys
import argparse

# Add current directory to path just in case
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import ConfigManager
from core.packager import AddonPackager
from core.repo import RepositoryGenerator
from core.git import GitClient

def cmd_init(args):
    """Initializes the workspace structure and default configuration."""
    print("Initializing workspace...")
    config_mgr = ConfigManager()
    config = config_mgr.load() # Creates default config.json if not existing
    
    # Create default directories
    addons_dir = config_mgr.get_absolute_path(config.get("addons_dir", "./src"))
    packages_dir = config_mgr.get_absolute_path(config.get("packages_dir", "./packages"))
    
    os.makedirs(addons_dir, exist_ok=True)
    os.makedirs(packages_dir, exist_ok=True)
    print(f"Created addons source directory: {addons_dir}")
    print(f"Created packages repository directory: {packages_dir}")
    
    # Create template .gitignore if not present
    gitignore_path = os.path.join(config_mgr.root_dir, ".gitignore")
    if not os.path.exists(gitignore_path):
        with open(gitignore_path, "w", encoding="utf-8") as f:
            f.write(
                "# Blender Extensions Deployer ignores\n"
                ".build_cache.json\n"
                "__pycache__/\n"
                "*.pyc\n"
                "*.pyo\n"
                ".idea/\n"
                ".vscode/\n"
                "*.bak\n"
                "# Feel free to un-ignore config.json if you want to track it, \n"
                "# but be careful of sharing absolute system paths.\n"
                "config.json\n"
            )
        print("Created .gitignore")
        
    # Auto-initialize Git if not already
    git_client = GitClient(config_mgr)
    if not git_client.is_git_repository():
        success, out = git_client.init_repository()
        if success:
            print("Initialized empty Git repository.")
        else:
            print(f"Warning: Failed to initialize Git: {out}")
            
    # Set default remote URL if provided in args or if we want to default it
    if args.remote_url:
        success, out = git_client.set_remote(args.remote_url)
        if success:
            print(f"Configured Git remote 'origin' to: {args.remote_url}")
        else:
            print(f"Warning: Failed to set Git remote: {out}")
    else:
        # Check if remote already exists and show it
        try:
            res = git_client._run_git(["remote", "get-url", "origin"])
            if res.returncode == 0:
                print(f"Active remote origin detected: {res.stdout.strip()}")
            else:
                # Suggest remote setting
                print("Note: No git remote configured. Run: git remote add origin <url>")
        except Exception:
            pass
            
    print("\nWorkspace initialization complete!")
    print("Configure your addons directory in config.json and place each addon in its own subfolder inside 'src/'.")

def cmd_check(args):
    """Checks the health and status of the project, addons, and system tools."""
    print("Running system check...\n")
    config_mgr = ConfigManager()
    config = config_mgr.load()
    
    # Validate configuration
    issues = config_mgr.validate()
    if issues:
        print("Configuration Issues Found:")
        for issue in issues:
            print(f"  [!] {issue}")
    else:
        print("  [OK] Configuration paths are valid.")
        
    # Git checks
    git_client = GitClient(config_mgr)
    if git_client.is_git_repository():
        print("  [OK] Git is initialized.")
        branch = git_client.get_current_branch()
        print(f"  [OK] Current branch: {branch}")
        has_changes = git_client.has_changes()
        print(f"  [OK] Working directory has changes: {has_changes}")
    else:
        print("  [!] Git is not initialized in the workspace root.")
        
    # Scan addons
    packager = AddonPackager(config_mgr)
    addons = packager.scan_addons()
    
    print(f"\nDiscovered Addons ({len(addons)}):")
    if not addons:
        print("  No addons found. Create folders containing 'blender_manifest.toml' inside your source directory.")
    else:
        for addon in addons:
            print(f"  - {addon['name']} ({addon['id']})")
            print(f"    Path: {addon['path']}")
            print(f"    Version: {addon['version']}")
            
            # Check build status
            zip_filename = f"{addon['id']}-{addon['version']}.zip"
            target_zip = os.path.join(packager.packages_dir, zip_filename)
            zip_exists = os.path.exists(target_zip)
            print(f"    Built ZIP status: {'[YES] Built' if zip_exists else '[NO] Not Built'} ({zip_filename})")

def cmd_build(args):
    """Packs addons into ZIP packages."""
    config_mgr = ConfigManager()
    config_mgr.load()
    
    packager = AddonPackager(config_mgr)
    addons = packager.scan_addons()
    
    if not addons:
        print("No addons found to build. Make sure folders inside the source directory have a valid 'blender_manifest.toml'.")
        return
        
    if args.addon:
        # Build specific addon
        target = next((a for a in addons if a["id"] == args.addon or a["folder_name"] == args.addon), None)
        if not target:
            print(f"Error: Addon '{args.addon}' not found in scan results.", file=sys.stderr)
            sys.exit(1)
        built, msg = packager.pack_addon(target, force=args.force)
        print(msg)
    else:
        # Build all addons
        print("Scanning and building addons...")
        results = packager.pack_all(force=args.force)
        built_count = 0
        for addon_id, res in results.items():
            print(f"  - {addon_id}: {res['message']}")
            if res["built"]:
                built_count += 1
        print(f"Build complete. Built/updated {built_count} package(s).")

def cmd_index(args):
    """Generates index.json and index.html repository pages using Blender."""
    config_mgr = ConfigManager()
    config_mgr.load()
    
    generator = RepositoryGenerator(config_mgr)
    success, msg = generator.generate_index()
    print(msg)
    if not success:
        sys.exit(1)

def cmd_deploy(args):
    """Packages all modified addons, updates the index, commits, and pushes to Git."""
    config_mgr = ConfigManager()
    config_mgr.load()
    
    # 1. Build packages
    print("=== Step 1: Building Addon Packages ===")
    packager = AddonPackager(config_mgr)
    results = packager.pack_all(force=args.force)
    built_count = sum(1 for res in results.values() if res["built"])
    print(f"Built/updated {built_count} packages.\n")
    
    # 2. Re-index
    print("=== Step 2: Generating Repository Index ===")
    generator = RepositoryGenerator(config_mgr)
    success, msg = generator.generate_index()
    print(msg)
    if not success:
        print("Deployment aborted due to index generation failure.", file=sys.stderr)
        sys.exit(1)
    print("")
    
    # 3. Git Deploy
    print("=== Step 3: Git Stage, Commit, and Push ===")
    git_client = GitClient(config_mgr)
    
    if not git_client.is_git_repository():
        print("Error: Git repository not initialized. Run 'python deploy.py init' first.", file=sys.stderr)
        sys.exit(1)
        
    if not git_client.has_changes():
        print("No changes detected in repository. Deployment is up to date.")
        return
        
    success, msg = git_client.run_deploy_flow(custom_commit_msg=args.message)
    print(msg)
    if not success:
        sys.exit(1)
        
    print("\n=== Deployment Successful ===")

def main():
    parser = argparse.ArgumentParser(
        description="Intelligent Blender Extensions Repository Deployment Tool"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Init Parser
    parser_init = subparsers.add_parser("init", help="Initialize workspace configuration and structure")
    parser_init.add_argument("--remote-url", help="Configure git remote origin URL")
    
    # Check Parser
    subparsers.add_parser("check", help="Check config, tool paths, and addon statuses")
    
    # Build Parser
    parser_build = subparsers.add_parser("build", help="Build addon ZIP packages")
    parser_build.add_argument("--addon", help="Build specific addon by folder name or extension ID")
    parser_build.add_argument("--force", action="store_true", help="Force rebuild zip packages even if files did not change")
    
    # Index Parser
    subparsers.add_parser("index", help="Re-generate index.json using Blender CLI")
    
    # Deploy Parser
    parser_deploy = subparsers.add_parser("deploy", help="Build, index, commit, and push changes")
    parser_deploy.add_argument("--message", "-m", help="Custom commit message")
    parser_deploy.add_argument("--force", action="store_true", help="Force rebuilding all zip packages")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
        
    # Route command
    commands = {
        "init": cmd_init,
        "check": cmd_check,
        "build": cmd_build,
        "index": cmd_index,
        "deploy": cmd_deploy
    }
    
    commands[args.command](args)

if __name__ == "__main__":
    main()
