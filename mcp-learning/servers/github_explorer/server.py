from fastmcp import FastMCP
import requests
import os
from typing import Optional, List
from dotenv import load_dotenv
from git import Repo, GitCommandError

load_dotenv()

mcp = FastMCP("GitHub Explorer")

# GitHub API configuration
GITHUB_API_BASE = "https://api.github.com"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")  # Optional, for higher rate limits

# Directory where the agent will check out code to work on it
WORKSPACE_DIR = os.path.abspath("./mcp_workspace")

# Ensure workspace exists
os.makedirs(WORKSPACE_DIR, exist_ok=True)


# In servers/github_explorer/server.py


def make_github_request(
    endpoint: str, method: str = "GET", json_data: dict = None
) -> dict:
    """Make a request to GitHub API."""
    headers = {}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    headers["Accept"] = "application/vnd.github.v3+json"

    # Changed from requests.get to requests.request to support POST/PUT
    response = requests.request(
        method=method,
        url=f"{GITHUB_API_BASE}{endpoint}",
        headers=headers,
        json=json_data,
    )

    response.raise_for_status()
    return response.json()


@mcp.tool()
def get_user_profile(username: str) -> str:
    """Get GitHub user profile information."""
    try:
        user_data = make_github_request(f"/users/{username}")

        profile = f"""
GitHub Profile: {user_data["login"]}
Name: {user_data.get("name", "Not provided")}
Bio: {user_data.get("bio", "Not provided")}
📍 Location: {user_data.get("location", "Not provided")}
🔗 Website: {user_data.get("blog", "Not provided")}
👥 Followers: {user_data["followers"]}
📌 Following: {user_data["following"]}
📊 Public Repos: {user_data["public_repos"]}
📦 Public Gists: {user_data["public_gists"]}
🕒 Created: {user_data["created_at"][:10]}
        """.strip()

        return profile
    except requests.exceptions.HTTPError as e:
        return f"Error fetching user profile: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


@mcp.tool()
def get_user_repos(username: str, limit: int = 10) -> str:
    """Get a user's repositories with sorting by stars."""
    try:
        repos_data = make_github_request(
            f"/users/{username}/repos?sort=stars&per_page={limit}"
        )

        if not repos_data:
            return f"No repositories found for user {username}"

        repos_info = []
        for repo in repos_data[:limit]:
            repos_info.append(
                f"""
📁 {repo["name"]}
   Description: {repo.get("description", "No description")}
   ⭐ Stars: {repo["stargazers_count"]}
   🍴 Forks: {repo["forks_count"]}
   📝 Language: {repo.get("language", "Not specified")}
   🔗 URL: {repo["html_url"]}
            """.strip()
            )

        return f"Top {len(repos_info)} repositories for {username}:\n" + "\n\n".join(
            repos_info
        )
    except requests.exceptions.HTTPError as e:
        return f"Error fetching repositories: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


@mcp.tool()
def search_repositories(
    query: str, language: Optional[str] = None, limit: int = 5
) -> str:
    """Search GitHub repositories by query and optional language filter."""
    try:
        search_url = f"/search/repositories?q={query}"
        if language:
            search_url += f"+language:{language}"
        search_url += f"&per_page={limit}&sort=stars"

        search_data = make_github_request(search_url)

        if search_data["total_count"] == 0:
            return f"No repositories found for query: {query}"

        results = []
        for repo in search_data["items"][:limit]:
            results.append(
                f"""
📁 {repo["full_name"]}
   Description: {repo.get("description", "No description")}
   ⭐ Stars: {repo["stargazers_count"]}
   🍴 Forks: {repo["forks_count"]}
   📝 Language: {repo.get("language", "Not specified")}
   🔗 URL: {repo["html_url"]}
            """.strip()
            )

        return (
            f"Search results for '{query}' ({search_data['total_count']} total):\n"
            + "\n\n".join(results)
        )
    except requests.exceptions.HTTPError as e:
        return f"Error searching repositories: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


@mcp.tool()
def get_repo_details(owner: str, repo: str) -> str:
    """Get detailed information about a specific repository."""
    try:
        repo_data = make_github_request(f"/repos/{owner}/{repo}")

        license_info = repo_data.get("license") or {}
        license_name = license_info.get("name", "No license")

        details = f"""
📁 Repository: {repo_data["full_name"]}
Description: {repo_data.get("description", "No description")}
⭐ Stars: {repo_data["stargazers_count"]}
🍴 Forks: {repo_data["forks_count"]}
👀 Watchers: {repo_data["watchers_count"]}
📝 Language: {repo_data.get("language", "Not specified")}
📄 License: {license_name}
❓ Open Issues: {repo_data["open_issues_count"]}
🕒 Created: {repo_data["created_at"][:10]}
📆 Last Updated: {repo_data["updated_at"][:10]}
🏠 URL: {repo_data["html_url"]}
📚 Clone URL: {repo_data["clone_url"]}
        """.strip()

        # Get README if available
        try:
            readme_data = make_github_request(f"/repos/{owner}/{repo}/readme")
            details += f"\n\n📖 README available at: {readme_data['download_url']}"
        except:
            details += "\n\n📖 No README found"

        return details
    except requests.exceptions.HTTPError as e:
        return f"Error fetching repository details: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


# Resources
@mcp.resource("github://user/{username}")
def get_user_resource(username: str) -> str:
    """Get GitHub user data as a resource."""
    try:
        user_data = make_github_request(f"/users/{username}")
        return f"""
User: {user_data["login"]}
Name: {user_data.get("name", "N/A")}
Bio: {user_data.get("bio", "N/A")}
Company: {user_data.get("company", "N/A")}
Blog: {user_data.get("blog", "N/A")}
Location: {user_data.get("location", "N/A")}
Email: {user_data.get("email", "N/A")}
Hireable: {user_data.get("hireable", "N/A")}
Twitter: {user_data.get("twitter_username", "N/A")}
Public Repos: {user_data["public_repos"]}
Followers: {user_data["followers"]}
Following: {user_data["following"]}
Created: {user_data["created_at"]}
Updated: {user_data["updated_at"]}
        """.strip()
    except Exception as e:
        return f"Error fetching user resource: {e}"


@mcp.resource("github://repo/{owner}/{repo}")
def get_repo_resource(owner: str, repo: str) -> str:
    """Get GitHub repository data as a resource."""
    try:
        repo_data = make_github_request(f"/repos/{owner}/{repo}")
        return f"""
Repository: {repo_data["full_name"]}
Description: {repo_data.get("description", "N/A")}
Stars: {repo_data["stargazers_count"]}
Forks: {repo_data["forks_count"]}
Watchers: {repo_data["watchers_count"]}
Language: {repo_data.get("language", "N/A")}
License: {repo_data.get("license", {}).get("name", "N/A")}
Open Issues: {repo_data["open_issues_count"]}
Created: {repo_data["created_at"]}
Updated: {repo_data["updated_at"]}
Pushed: {repo_data["pushed_at"]}
URL: {repo_data["html_url"]}
        """.strip()
    except Exception as e:
        return f"Error fetching repository resource: {e}"


# ==========================================
# 🛠️ NEW GIT OPERATIONS (Write Access)
# ==========================================


def get_auth_url(clone_url: str) -> str:
    """Injects the GITHUB_TOKEN into the URL for authenticated push/pull."""
    if not GITHUB_TOKEN:
        return clone_url

    # Clean up the URL just in case
    clean_url = clone_url.strip()

    # If it already has a token (https://oauth2:...@), don't add it again
    if "@github.com" in clean_url and "oauth2" in clean_url:
        return clean_url

    if clean_url.startswith("https://"):
        return clean_url.replace("https://", f"https://oauth2:{GITHUB_TOKEN}@")
    return clean_url


@mcp.tool()
def clone_repository(repo_url: str, local_folder_name: str) -> str:
    """
    Clone a GitHub repository to the local workspace to work on it.
    Args:
        repo_url: The full HTTPS URL (e.g., https://github.com/owner/repo.git)
        local_folder_name: Name of the folder to create in the workspace.
    """
    try:
        destination = os.path.join(WORKSPACE_DIR, local_folder_name)

        if os.path.exists(destination):
            return (
                f"Error: Destination '{local_folder_name}' already exists in workspace."
            )

        auth_url = get_auth_url(repo_url)
        Repo.clone_from(auth_url, destination)
        return f"✅ Successfully cloned '{repo_url}' to '{destination}'"
    except GitCommandError as e:
        return f"❌ Git Error: {e}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_status(local_folder_name: str) -> str:
    """Check the status of the local repository (changed files)."""
    try:
        repo_path = os.path.join(WORKSPACE_DIR, local_folder_name)
        repo = Repo(repo_path)
        return f"📅 Branch: {repo.active_branch}\n\n{repo.git.status()}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_add(local_folder_name: str, files: List[str]) -> str:
    """
    Stage files for commit.
    Args:
        local_folder_name: The folder name in workspace.
        files: List of filenames to add (use ["."] for all).
    """
    try:
        repo_path = os.path.join(WORKSPACE_DIR, local_folder_name)
        repo = Repo(repo_path)
        repo.index.add(files)
        return f"✅ Staged files: {files}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_commit(local_folder_name: str, message: str) -> str:
    """Commit staged changes."""
    try:
        repo_path = os.path.join(WORKSPACE_DIR, local_folder_name)
        repo = Repo(repo_path)
        commit = repo.index.commit(message)
        return f"✅ Committed: [{commit.hexsha[:7]}] {message}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_pull(local_folder_name: str) -> str:
    """Pull latest changes from remote."""
    try:
        repo_path = os.path.join(WORKSPACE_DIR, local_folder_name)
        repo = Repo(repo_path)
        origin = repo.remotes.origin
        origin.pull()
        return "✅ Pull successful"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_push(local_folder_name: str, branch: Optional[str] = None) -> str:
    """
    Push committed changes to remote.
    If 'branch' is not provided, pushes the current active branch.
    """
    try:
        repo_path = os.path.join(WORKSPACE_DIR, local_folder_name)
        repo = Repo(repo_path)
        origin = repo.remotes.origin

        # 1. Determine Branch
        if branch:
            target_branch = branch
        else:
            target_branch = repo.active_branch.name

        # 2. Push with set-upstream to link local branch to remote
        # This handles the "master" vs "main" creation automatically
        result = origin.push(
            refspec=f"{target_branch}:{target_branch}", set_upstream=True
        )

        # 3. Parse Result
        summary = result[0].summary
        if result[0].flags & result[0].ERROR:
            return f"❌ Push Failed: {summary}. (Check if GITHUB_TOKEN has 'repo' permissions)"

        return f"✅ Pushed branch '{target_branch}' to remote. Result: {summary}"
    except Exception as e:
        return f"Error pushing: {e}"


@mcp.tool()
def init_local_repository(local_folder_name: str) -> str:
    """
    Creates a new folder in the workspace and initializes it as a local Git repository.
    This is the first step before creating files and pushing to remote.
    """
    try:
        destination = os.path.join(WORKSPACE_DIR, local_folder_name)

        if os.path.exists(destination):
            # If the directory exists but is not a repo, it needs to be made one.
            if os.path.isdir(os.path.join(destination, ".git")):
                return f"Error: Directory '{local_folder_name}' already exists and is a Git repository."
            # If it's an empty folder, we proceed to init

        # Create directory if it doesn't exist
        os.makedirs(destination, exist_ok=True)

        # Initialize the repository
        Repo.init(destination)

        return (
            f"✅ Successfully initialized new local Git repository in '{destination}'"
        )
    except GitCommandError as e:
        return f"❌ Git Error during init: {e}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def create_remote_repository(
    name: str, description: Optional[str] = None, private: bool = False
) -> str:
    """
    Creates a new repository on GitHub via the API.
    Args:
        name: The name of the new repository.
        description: A short description of the repository.
        private: Whether the repository should be private (True) or public (False).
    """
    try:
        # 1. Create the remote repo via GitHub API
        payload = {
            "name": name,
            "description": description or "",
            "private": private,
            "auto_init": False,  # We'll manage initialization locally
        }

        repo_data = make_github_request("/user/repos", method="POST", json_data=payload)

        if not repo_data:
            return f"Error: Received empty response when creating repo '{name}'. Check logs for details."

        clone_url = repo_data.get("clone_url")
        if not clone_url:
            return f"Error: Repository created but clone URL not found in response. Status: {repo_data.get('message', 'N/A')}"

        return f"✅ Remote repository '{name}' created successfully.\nClone URL: {clone_url}"
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 422:
            return f"❌ GitHub Error: Repository name '{name}' already exists or contains invalid characters."
        return f"❌ GitHub API Error: {e}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_set_remote(
    local_folder_name: str, remote_url: str, remote_name: str = "origin"
) -> str:
    """
    Sets the remote origin URL with authentication token injected.
    """
    try:
        repo_path = os.path.join(WORKSPACE_DIR, local_folder_name)
        repo = Repo(repo_path)

        # 1. Inject Token
        auth_url = get_auth_url(remote_url)

        # 2. Update Remote
        if remote_name in repo.remotes:
            repo.delete_remote(remote_name)

        repo.create_remote(remote_name, url=auth_url)

        # Mask token for display
        safe_url = (
            remote_url.replace(GITHUB_TOKEN, "HIDDEN_TOKEN")
            if GITHUB_TOKEN
            else remote_url
        )

        return f"✅ Remote '{remote_name}' configured successfully.\nURL: {safe_url}"
    except Exception as e:
        return f"Error setting remote: {e}"


# Resource: Read files from the cloned workspace
@mcp.resource("workspace://{folder}/{filepath}")
def get_workspace_file(folder: str, filepath: str) -> str:
    """Read a file from the local workspace."""
    full_path = os.path.join(WORKSPACE_DIR, folder, filepath)
    if os.path.exists(full_path):
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()
    return "File not found"


@mcp.prompt("github_explorer_persona")
def read_prompt() -> str:
    return "I am a github explorer. I can get user profile, repositories and search repositories."


if __name__ == "__main__":
    mcp.run(transport="stdio")
