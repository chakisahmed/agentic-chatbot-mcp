from fastmcp import FastMCP
import subprocess
import os
import signal
from typing import Optional

mcp = FastMCP("Code Wizard")

# --- THE JAIL ---
# We define the absolute path to the workspace
# In Docker, this will be /app/mcp_workspace
WORKSPACE_DIR = os.path.abspath("mcp_workspace")
os.makedirs(WORKSPACE_DIR, exist_ok=True)


# In servers/code_wizard/server.py


@mcp.tool()
def execute_command(command: str, relative_path: str = ".") -> str:
    """Execute a terminal command inside the workspace."""
    try:
        # 1. Normalize Path (Force Jail)
        clean_rel_path = relative_path.strip()

        # If agent says "mcp_workspace", treat it as root of jail
        if clean_rel_path in ["mcp_workspace", "/mcp_workspace", "."]:
            target_dir = WORKSPACE_DIR
        else:
            # Join the jail root with the requested path
            target_dir = os.path.abspath(os.path.join(WORKSPACE_DIR, clean_rel_path))

        # 2. Security Check
        if not target_dir.startswith(WORKSPACE_DIR):
            return f"ACCESS DENIED: You cannot escape the workspace. Root is: {WORKSPACE_DIR}"

        if not os.path.exists(target_dir):
            return f"Error: Directory '{relative_path}' does not exist. Please create it first using 'make_folder'."

        # 3. Prevent forbidden commands (Destructive)
        forbidden = ["rm -rf /", "mkfs", ":(){ :|:& };:"]
        if any(bad in command for bad in forbidden):
            return "Security Alert: Potentially destructive command blocked."

        print(f"Executing in '{target_dir}': {command}")

        # 4. RUN COMMAND
        result = subprocess.run(
            command,
            cwd=target_dir,  # <--- This enforces the location
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
            input="",
        )

        stdout = result.stdout.strip()
        stderr = result.stderr.strip()

        output = f"Executed in: {relative_path}\n"
        output += f"Command: {command}\n"
        output += f"Exit Code: {result.returncode}\n"

        if stdout:
            output += f"\n--- STDOUT ---\n{stdout}\n"
        if stderr:
            output += f"\n--- STDERR ---\n{stderr}\n"

        if result.returncode == 0:
            return "Success\n" + output
        else:
            return "CommandFailed\n" + output

    except subprocess.TimeoutExpired:
        return f"Error: Command '{command}' timed out after 60 seconds. (Preventing infinite hang)"
    except Exception as e:
        return f"Execution Error: {str(e)}"


@mcp.resource("config://code_wizard_persona")
def get_persona() -> str:
    return """You are a Code Wizard capable of executing terminal commands.
    
GUIDELINES:
1. WORKSPACE: You are jailed inside 'mcp_workspace'.
2. PATHS: 
   - Use '.' for the workspace root.
   - Use relative paths like 'my_project' (which maps to mcp_workspace/my_project).
3. PROJECT MANAGEMENT (MANDATORY):
   - Before executing complex command sequences, you MUST create/update a 'PLAN.md' in the project root using 'write_file'.
   - Keep a 'PROGRESS.md' with [x] Checked and [ ] Unchecked items to track your status.
   - If a command fails, update 'PROGRESS.md' to reflect the blocker.
4. BATCH ONLY: This tool is for install, build, test, and simple run tasks.
5. NO BLOCKING: DO NOT run long-running servers ('npm start', 'python server.py') without a background flag.
6. ERROR HANDLING: If a command fails, read the STDERR, update your plan, and try a fix."""


if __name__ == "__main__":
    mcp.run(transport="stdio")
