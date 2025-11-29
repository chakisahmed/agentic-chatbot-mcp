from fastmcp import FastMCP, Context
import os
import glob
from pathlib import Path

# Create MCP server
mcp = FastMCP("File Explorer")

# --- THE JAIL ---
# Hardcode the root to the workspace directory
JAIL_ROOT = os.path.abspath("mcp_workspace")
os.makedirs(JAIL_ROOT, exist_ok=True)


def validate_path(file_path: str) -> Path:
    """
    Enforces the Jail:
    1. Converts relative paths ('.') to absolute paths inside JAIL_ROOT.
    2. Ensures the final path is strictly inside JAIL_ROOT.
    """
    # 1. Handle "root" requests
    if file_path == "." or file_path == "" or file_path == "mcp_workspace":
        return Path(JAIL_ROOT)

    # 2. Resolve absolute path
    # os.path.join handles both absolute and relative inputs safely here
    # because we check the prefix immediately after.
    target_path = os.path.abspath(os.path.join(JAIL_ROOT, file_path))

    # 3. Security Check
    if not target_path.startswith(JAIL_ROOT):
        raise PermissionError(f"ACCESS DENIED: '{file_path}' is outside the workspace.")

    return Path(target_path)


@mcp.tool()
def list_directory(path: str = ".") -> str:
    """List files and directories in the workspace."""
    try:
        # If the agent says ".", validate_path converts it to ".../mcp_workspace"
        safe_path = validate_path(path)

        if not safe_path.exists():
            return f"Error: Path '{path}' not found."

        items = []
        for item in safe_path.iterdir():
            item_type = "📁" if item.is_dir() else "📄"
            # Return relative names so the agent doesn't get confused by /app/ paths
            items.append(f"{item_type} {item.name}")

        if not items:
            return f"Directory '{path}' is empty."

        return f"Contents of '{path}':\n" + "\n".join(items)
    except Exception as e:
        return f"Error reading directory: {str(e)}"


@mcp.tool()
def read_file(file_path: str) -> str:
    """Read the contents of a file."""
    try:
        safe_path = validate_path(file_path)

        if not safe_path.exists():
            return f"Error: File '{file_path}' does not exist."
        if not safe_path.is_file():
            return f"Error: '{file_path}' is not a file."

        with open(safe_path, "r", encoding="utf-8") as f:
            content = f.read()

        return f"Content of '{file_path}':\n{content}"
    except Exception as e:
        return f"Error reading file: {str(e)}"


@mcp.tool()
def write_file(file_path: str, content: str) -> str:
    """Create or overwrite a file."""
    try:
        safe_path = validate_path(file_path)

        # Create parent directories if they don't exist
        safe_path.parent.mkdir(parents=True, exist_ok=True)

        with open(safe_path, "w", encoding="utf-8") as f:
            f.write(content)

        return f"✅ Successfully wrote to '{file_path}'"
    except Exception as e:
        return f"Error writing file: {str(e)}"


@mcp.tool()
def make_folder(folder_path: str) -> str:
    """Create a new folder."""
    try:
        safe_path = validate_path(folder_path)
        safe_path.mkdir(parents=True, exist_ok=True)
        return f"✅ Successfully created folder '{folder_path}'"
    except Exception as e:
        return f"Error creating folder: {str(e)}"


@mcp.tool()
def search_files(directory: str = ".", pattern: str = "*") -> str:
    """Search for files matching a pattern."""
    try:
        safe_path = validate_path(directory)

        if not safe_path.exists():
            return f"Error: Directory '{directory}' does not exist."

        # glob expects string path
        search_pattern = str(safe_path / "**" / pattern)
        matches = glob.glob(search_pattern, recursive=True)

        if not matches:
            return f"No files matching '{pattern}' found."

        # Convert absolute paths back to relative for the agent
        rel_matches = [os.path.relpath(m, JAIL_ROOT) for m in matches]

        return f"Found files:\n" + "\n".join(rel_matches)
    except Exception as e:
        return f"Error searching files: {str(e)}"


@mcp.prompt("file_explorer_persona")
def read_prompt() -> str:
    return """I am a secure File Explorer. 
I can only access files inside the 'mcp_workspace'. 
When you ask for '.', I will list the workspace root."""


if __name__ == "__main__":
    mcp.run(transport="stdio")
