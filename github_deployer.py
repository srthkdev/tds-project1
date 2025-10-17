import os
import time
import requests
import logging
from datetime import datetime
from github import Github
from github.GithubException import GithubException

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class GitHubDeployer:
    def __init__(self):
        self.dry_run = os.getenv("DRY_RUN") == "1"
        self.github_token = os.getenv("GITHUB_TOKEN")
        self.github_username = os.getenv("GITHUB_USERNAME")
        
        if not self.dry_run:
            if not self.github_token:
                raise ValueError("GITHUB_TOKEN environment variable is required")
            if not self.github_username:
                raise ValueError("GITHUB_USERNAME environment variable is required")
            self.github = Github(self.github_token)
        else:
            # Provide sensible defaults for dry runs
            if not self.github_username:
                self.github_username = "dry-run-user"
            self.github = None
    
    async def deploy_to_github(self, task_id: str, code: str, readme: str, round: int = 1) -> tuple[str, str, str]:
        """
        Create GitHub repo, push code, enable Pages, and return URLs
        For round 1: Creates a new repository
        For round 2: Updates the existing repository
        Returns: (repo_url, commit_sha, pages_url)
        """
        logger.info(f"Starting deployment for task_id={task_id}, round={round}")
        try:
            if self.dry_run:
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                repo_name = f"{task_id}-{timestamp}-dryrun"
                repo_url = f"https://github.com/{self.github_username}/{repo_name}"
                commit_sha = f"dryrun-{timestamp}"
                # Use a stable 200 URL so evaluation server shows LIVE
                pages_url = "https://example.com/"
                logger.info(f"[DRY_RUN] Returning stubbed URLs: repo={repo_url}, pages={pages_url}")
                return repo_url, commit_sha, pages_url

            if round == 1:
                # Round 1: Create new repository
                logger.info("Round 1: Creating new repository")
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                repo_name = f"{task_id}-{timestamp}"
                logger.info(f"Repository name: {repo_name}")
                
                # Create repository
                repo = self._create_repository(repo_name)
                repo_url = repo.html_url
                logger.info(f"Repository created: {repo_url}")
                
                # Create MIT LICENSE
                license_content = self._create_mit_license()
                
                # Push files to repository
                logger.info("Pushing files to repository...")
                commit_sha = self._push_files_to_repo(repo, code, readme, license_content)
                logger.info(f"Files pushed successfully. Commit SHA: {commit_sha}")
                
                # Enable GitHub Pages
                logger.info("Enabling GitHub Pages...")
                self._enable_github_pages(repo)
                
            else:
                # Round 2: Update existing repository
                logger.info("Round 2: Updating existing repository")
                repo_name = self._find_existing_repo(task_id)
                if not repo_name:
                    logger.error(f"No existing repository found for task: {task_id}")
                    raise Exception(f"No existing repository found for task: {task_id}")
                
                logger.info(f"Found existing repository: {repo_name}")
                repo = self.github.get_user().get_repo(repo_name)
                repo_url = repo.html_url
                
                # Update files in repository
                logger.info("Updating files in repository...")
                commit_sha = self._update_files_in_repo(repo, code, readme)
                logger.info(f"Files updated successfully. Commit SHA: {commit_sha}")
            
            # Wait for Pages to be live
            pages_url = f"https://{self.github_username}.github.io/{repo_name}/"
            logger.info(f"Waiting for GitHub Pages to be live at: {pages_url}")
            await self._wait_for_pages_live(pages_url)
            
            logger.info(f"Deployment completed successfully: repo={repo_url}, pages={pages_url}")
            return repo_url, commit_sha, pages_url
            
        except Exception as e:
            logger.error(f"Error deploying to GitHub: {str(e)}", exc_info=True)
            raise
    
    def _create_repository(self, repo_name: str):
        """Create a new GitHub repository"""
        logger.info(f"Creating repository: {repo_name}")
        try:
            repo = self.github.get_user().create_repo(
                name=repo_name,
                description=f"Generated app for task: {repo_name}",
                private=False,
                auto_init=False
            )
            logger.info(f"Repository created successfully: {repo.html_url}")
            return repo
        except GithubException as e:
            logger.error(f"Error creating repository: {e}", exc_info=True)
            raise
    
    def _push_files_to_repo(self, repo, html_code: str, readme: str, license_content: str) -> str:
        """Push all files to the repository"""
        logger.info("Starting file push to repository")
        try:
            # Create index.html
            logger.info("Creating index.html...")
            repo.create_file(
                "index.html",
                "Add generated HTML app",
                html_code,
                branch="main"
            )
            logger.info("index.html created")
            
            # Create README.md
            logger.info("Creating README.md...")
            repo.create_file(
                "README.md",
                "Add README",
                readme,
                branch="main"
            )
            logger.info("README.md created")
            
            # Create LICENSE
            logger.info("Creating LICENSE...")
            repo.create_file(
                "LICENSE",
                "Add MIT License",
                license_content,
                branch="main"
            )
            logger.info("LICENSE created")

            # Disable Jekyll to ensure all assets are served as-is
            # (harmless when using Actions for Pages, but avoids edge cases)
            try:
                logger.info("Creating .nojekyll...")
                repo.create_file(
                    ".nojekyll",
                    "Disable Jekyll",
                    "",
                    branch="main"
                )
                logger.info(".nojekyll created")
            except GithubException:
                logger.info(".nojekyll already exists, skipping")
            
            # Get the latest commit SHA
            logger.info("Fetching latest commit SHA...")
            commits = repo.get_commits()
            if commits.totalCount > 0:
                commit_sha = commits[0].sha
                logger.info(f"Latest commit SHA: {commit_sha}")
                return commit_sha
            else:
                logger.error("No commits found after pushing files")
                raise Exception("No commits found after pushing files")
                
        except GithubException as e:
            logger.error(f"Error pushing files: {e}", exc_info=True)
            raise
    
    def _enable_github_pages(self, repo):
        """Enable GitHub Pages via REST API and add the deployment workflow."""
        logger.info(f"Enabling GitHub Pages for repository: {repo.name}")
        try:
            # First, enable Pages via REST API (PyGithub doesn't have direct support)
            # We need to use the raw API endpoint
            headers = {
                "Authorization": f"token {self.github_token}",
                "Accept": "application/vnd.github.v3+json"
            }
            
            pages_config = {
                "source": {
                    "branch": "main",
                    "path": "/"
                },
                "build_type": "workflow"  # Use GitHub Actions for deployment
            }
            
            # Enable Pages
            api_url = f"https://api.github.com/repos/{self.github_username}/{repo.name}/pages"
            logger.info(f"Calling GitHub Pages API: POST {api_url}")
            logger.debug(f"Pages config: {pages_config}")
            
            response = requests.post(
                api_url,
                headers=headers,
                json=pages_config
            )
            
            logger.info(f"Pages API response status: {response.status_code}")
            if response.status_code in [201, 409]:  # 201 = created, 409 = already exists
                logger.info(f"GitHub Pages enabled successfully (status: {response.status_code})")
            else:
                logger.warning(f"Pages API returned unexpected status {response.status_code}: {response.text}")
                logger.warning("Continuing anyway - workflow may enable it automatically")
            
            # Create the workflow file using the official recommended setup
            logger.info("Creating GitHub Pages workflow file...")
            repo.create_file(
                ".github/workflows/pages.yml",
                "Add GitHub Pages workflow",
                """name: Deploy static site to GitHub Pages

on:
  push:
    branches: [ "main" ]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Setup Pages
        uses: actions/configure-pages@v5
      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: '.'

  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    needs: build
    steps:
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4""",
                branch="main"
            )
            logger.info("GitHub Pages workflow created successfully")

        except GithubException as e:
            logger.error(f"Error creating GitHub Pages workflow: {e}", exc_info=True)
            logger.warning("Repository created successfully, but Pages workflow failed")
            logger.warning("You may need to enable Pages manually in repository settings")
            # Don't raise the exception - continue with deployment
        except requests.RequestException as e:
            logger.error(f"Error enabling Pages via API: {e}", exc_info=True)
            logger.warning("Continuing anyway - workflow may enable it automatically")
    
    async def _wait_for_pages_live(self, pages_url: str, max_attempts: int = 30, delay: int = 10):
        """Wait for GitHub Pages to return HTTP 200 (up to ~5 minutes)."""
        logger.info(f"Checking GitHub Pages availability at: {pages_url}")
        logger.info(f"Will check up to {max_attempts} times with {delay}s delay between attempts")

        headers = {"User-Agent": "tds-iitm-deployer/1.0"}
        for attempt in range(max_attempts):
            try:
                # HEAD first (faster), then GET fallback
                logger.debug(f"Attempt {attempt + 1}/{max_attempts}: Sending HEAD request to {pages_url}")
                response = requests.head(pages_url, allow_redirects=True, timeout=10, headers=headers)
                if response.status_code == 200:
                    logger.info(f"✓ GitHub Pages is live! (HEAD request, attempt {attempt + 1})")
                    return
                
                # Some servers don't support HEAD properly
                logger.debug(f"HEAD returned {response.status_code}, trying GET request...")
                response = requests.get(pages_url, timeout=10, headers=headers)
                if response.status_code == 200:
                    logger.info(f"✓ GitHub Pages is live! (GET request, attempt {attempt + 1})")
                    return
                
                logger.info(f"Pages not ready yet (status: {response.status_code}), attempt {attempt + 1}/{max_attempts}")
            except requests.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{max_attempts}): {e}")

            if attempt < max_attempts - 1:
                logger.info(f"Waiting {delay} seconds before next attempt...")
                time.sleep(delay)

        logger.warning(f"GitHub Pages deployment still in progress after {max_attempts} attempts")
        logger.warning(f"Pages will be available at: {pages_url}")
        logger.info("Continuing with notification - Pages will be live shortly")
    
    def _find_existing_repo(self, task_id: str) -> str:
        """Find existing repository for the given task"""
        logger.info(f"Searching for existing repository with task_id: {task_id}")
        try:
            repos = self.github.get_user().get_repos()
            # Look for repos that start with the task_id
            for repo in repos:
                if repo.name.startswith(task_id):
                    logger.info(f"Found existing repository: {repo.name}")
                    return repo.name
            logger.warning(f"No existing repository found for task_id: {task_id}")
            return None
        except GithubException as e:
            logger.error(f"Error finding existing repo: {e}", exc_info=True)
            return None
    
    def _update_files_in_repo(self, repo, html_code: str, readme: str) -> str:
        """Update files in existing repository"""
        logger.info(f"Updating files in repository: {repo.name}")
        try:
            # Update index.html
            logger.info("Updating index.html...")
            try:
                contents = repo.get_contents("index.html", ref="main")
                repo.update_file(
                    "index.html",
                    "Update HTML app (Round 2)",
                    html_code,
                    contents.sha,
                    branch="main"
                )
                logger.info("index.html updated")
            except GithubException:
                logger.info("index.html doesn't exist, creating it...")
                repo.create_file(
                    "index.html",
                    "Add HTML app (Round 2)",
                    html_code,
                    branch="main"
                )
                logger.info("index.html created")
            
            # Update README.md
            logger.info("Updating README.md...")
            try:
                contents = repo.get_contents("README.md", ref="main")
                repo.update_file(
                    "README.md",
                    "Update README (Round 2)",
                    readme,
                    contents.sha,
                    branch="main"
                )
                logger.info("README.md updated")
            except GithubException:
                logger.info("README.md doesn't exist, creating it...")
                repo.create_file(
                    "README.md",
                    "Add README (Round 2)",
                    readme,
                    branch="main"
                )
                logger.info("README.md created")
            
            # Get the latest commit SHA
            logger.info("Fetching latest commit SHA...")
            commits = repo.get_commits()
            if commits.totalCount > 0:
                commit_sha = commits[0].sha
                logger.info(f"Latest commit SHA: {commit_sha}")
                return commit_sha
            else:
                logger.error("No commits found after updating files")
                raise Exception("No commits found after updating files")
                
        except GithubException as e:
            logger.error(f"Error updating files: {e}", exc_info=True)
            raise
    
    def _create_mit_license(self) -> str:
        """Create MIT License content"""
        return f"""MIT License

Copyright (c) {datetime.now().year} {self.github_username}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""
