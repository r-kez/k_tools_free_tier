import subprocess
import os
import sys

class GitClient:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.config = config_manager.config
        self.root_dir = config_manager.root_dir
        self.git_config = self.config.get("git", {})
        
        self.remote = self.git_config.get("remote", "origin")
        self.branch = self.git_config.get("branch", "main")
        self.commit_msg = self.git_config.get("commit_message", "Deploy: Update extensions repository")

    def _run_git(self, args):
        """Helper to run a git command in the repository root."""
        try:
            result = subprocess.run(
                ["git"] + args,
                cwd=self.root_dir,
                capture_output=True,
                text=True,
                check=False
            )
            return result
        except FileNotFoundError:
            raise RuntimeError("Git command line tool not found in system PATH.")

    def is_git_repository(self):
        """Verifies if the workspace is a git repository."""
        try:
            result = self._run_git(["rev-parse", "--is-inside-work-tree"])
            return result.returncode == 0
        except Exception:
            return False

    def init_repository(self):
        """Initializes git in the workspace root."""
        try:
            result = self._run_git(["init"])
            return result.returncode == 0, result.stdout or result.stderr
        except Exception as e:
            return False, str(e)

    def set_remote(self, url):
        """Sets or updates the origin remote URL."""
        try:
            # Check if remote already exists
            check = self._run_git(["remote", "get-url", self.remote])
            if check.returncode == 0:
                result = self._run_git(["remote", "set-url", self.remote, url])
            else:
                result = self._run_git(["remote", "add", self.remote, url])
            return result.returncode == 0, result.stdout or result.stderr
        except Exception as e:
            return False, str(e)

    def has_changes(self):
        """Checks if there are unstaged or staged changes in the workspace."""
        try:
            result = self._run_git(["status", "--porcelain"])
            if result.returncode == 0:
                # If stdout is not empty, there are changes
                return len(result.stdout.strip()) > 0
            return False
        except Exception:
            return False

    def get_current_branch(self):
        """Returns the name of the current active branch."""
        try:
            result = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])
            if result.returncode == 0:
                return result.stdout.strip()
            return None
        except Exception:
            return None

    def stage_changes(self):
        """Stages all changes in the workspace (git add .)."""
        try:
            # We add everything (subject to .gitignore)
            result = self._run_git(["add", "."])
            return result.returncode == 0, result.stdout or result.stderr
        except Exception as e:
            return False, str(e)

    def commit(self, message=None):
        """Commits staged changes."""
        if message is None:
            message = self.commit_msg
            
        try:
            result = self._run_git(["commit", "-m", message])
            return result.returncode == 0, result.stdout or result.stderr
        except Exception as e:
            return False, str(e)

    def push(self):
        """Pushes the current branch to the configured remote."""
        try:
            # First try pushing to the configured branch
            result = self._run_git(["push", "-u", self.remote, self.branch])
            return result.returncode == 0, result.stdout or result.stderr
        except Exception as e:
            return False, str(e)
            
    def run_deploy_flow(self, custom_commit_msg=None):
        """Executes the standard stage-commit-push sequence."""
        if not self.is_git_repository():
            return False, "Not a git repository. Please initialize git first."
            
        if not self.has_changes():
            return True, "No changes detected to commit/push."
            
        # Stage
        success, out = self.stage_changes()
        if not success:
            return False, f"Failed to stage files: {out}"
            
        # Commit
        msg = custom_commit_msg if custom_commit_msg else self.commit_msg
        success, out = self.commit(msg)
        if not success:
            return False, f"Failed to commit: {out}"
            
        # Push if configured
        if self.git_config.get("auto_push", True):
            print(f"Pushing to remote {self.remote} on branch {self.branch}...")
            success, out = self.push()
            if not success:
                return False, f"Failed to push to remote: {out}"
            return True, "Successfully committed and pushed changes to remote repository."
            
        return True, f"Successfully committed changes locally: {out}"
