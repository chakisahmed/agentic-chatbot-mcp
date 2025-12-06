from pathlib import Path
from fastmcp import FastMCP, Context
import ast
import os
import urllib.request
from mcp import types

mcp = FastMCP("Code Doctor")


async def validate_path(file_path: str, ctx: Context) -> str:
    """
    Security Helper:
    1. Fetches allowed roots from client.
    2. Checks if file_path is inside one of them.
    3. Returns the absolute path if safe, raises PermissionError if not.
    """
    # 1. Get Allowed Roots (Async Network Call)
    try:
        roots_result = await ctx.session.list_roots()
    except Exception as e:
        raise RuntimeError(f"Failed to fetch permissions: {e}")

    # 2. Parse Roots (URI -> System Path)
    allowed_dirs = []
    for root in roots_result.roots:
        # FIX: Convert FileUrl object to string explicitly!
        uri_str = str(root.uri)

        clean_uri = uri_str.replace("file://", "")
        # Windows fix: remove leading slash if needed (e.g. /C:/...)
        if os.name == "nt" and clean_uri.startswith("/"):
            clean_uri = clean_uri[1:]

        system_path = os.path.abspath(urllib.request.url2pathname(clean_uri))
        allowed_dirs.append(system_path)

    # 3. Normalize Target
    target_path = os.path.realpath(os.path.abspath(file_path))

    # 4. Check Containment
    is_allowed = False
    for allowed_dir in allowed_dirs:
        real_allowed = os.path.realpath(allowed_dir)
        try:
            # commonpath ensures target_path is a child of allowed_dir
            if os.path.commonpath([real_allowed, target_path]) == real_allowed:
                is_allowed = True
                break
        except ValueError:
            continue  # Different drives

    if not is_allowed:
        raise PermissionError(
            f"ACCESS DENIED: {target_path} is outside allowed roots: {allowed_dirs}"
        )

    return Path(target_path)


@mcp.tool()
async def list_code_structure(file_path: str, ctx: Context) -> str:
    """Read file structure (classes/functions) safely."""
    try:
        # ✅ Secure Check
        safe_path = await validate_path(file_path, ctx)

        if not os.path.exists(safe_path):
            return f"Error: File {file_path} not found."

        with open(safe_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read())

        summary = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                args = [arg.arg for arg in node.args.args]
                summary.append(f"Function: {node.name}({', '.join(args)})")
            elif isinstance(node, ast.ClassDef):
                summary.append(f"Class: {node.name}")

        return "\n".join(summary) if summary else "No classes or functions found."
    except PermissionError as e:
        return f"⛔ {e}"
    except Exception as e:
        return f"Parse Error: {str(e)}"


@mcp.tool()
async def get_function_source(file_path: str, function_name: str, ctx: Context) -> str:
    """Extract source code of a specific function safely."""
    try:
        # ✅ Secure Check
        safe_path = await validate_path(file_path, ctx)

        if not os.path.exists(safe_path):
            return f"Error: File {file_path} not found."

        with open(safe_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            tree = ast.parse("".join(lines))

        for node in ast.walk(tree):
            if (
                isinstance(node, (ast.FunctionDef, ast.ClassDef))
                and node.name == function_name
            ):
                start = node.lineno - 1
                end = node.end_lineno
                return "".join(lines[start:end])

        return f"Function '{function_name}' not found."
    except PermissionError as e:
        return f"⛔ {e}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
async def check_syntax(file_path: str, ctx: Context) -> str:
    """Check syntax safely."""
    try:
        # ✅ Secure Check
        safe_path = await validate_path(file_path, ctx)

        if not os.path.exists(safe_path):
            return f"Error: File {file_path} not found."

        with open(safe_path, "r", encoding="utf-8") as f:
            ast.parse(f.read())
        return "✅ No syntax errors found."
    except PermissionError as e:
        return f"⛔ {e}"
    except SyntaxError as e:
        return f"❌ Syntax Error on line {e.lineno}: {e.msg}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
async def smart_audit(file_path: str, ctx: Context) -> str:
    """
    Reads a file (securely) and asks the LLM to review it for bugs/security issues.
    """
    # 1. Secure Read
    try:
        await ctx.session.send_log_message(
            level="info",
            data=f"Starting audit for {file_path}",
        )
        safe_path = await validate_path(file_path, ctx)
        if not os.path.exists(safe_path):
            return f"Error: File {file_path} not found."

        await ctx.session.send_progress_notification("audit_task", 0, 100)

        with open(safe_path, "r", encoding="utf-8") as f:
            code_content = f.read()
    except Exception as e:
        return f"Error reading file: {e}"

    # 2. Construct the Sampling Payload
    # We create a "User" message containing the code to send UP to the Client
    await ctx.session.send_log_message(
        level="debug", data=f"File read successfully ({len(code_content)} bytes)"
    )
    await ctx.session.send_progress_notification("audit_task", 50, 100)
    messages = [
        types.SamplingMessage(
            role="user",
            content=types.TextContent(
                type="text",
                text=f"Please audit the following Python code for security vulnerabilities, logic errors, and best practices:\n\n{code_content}",
            ),
        )
    ]

    # 3. Call the LLM (The "Reverse" Call) 🔄
    try:
        # This sends the request to DeepSeek (via your Client)
        result = await ctx.session.create_message(
            messages=messages,
            max_tokens=2000,
            system_prompt="You are a Senior Security Engineer. Provide a concise, bulleted audit.",
        )

        # 4. Return the LLM's thoughts as the Tool Result
        await ctx.session.send_progress_notification("audit_task", 100, 100)
        response_text = result.content.text
        return f"🔍 SMART AUDIT REPORT for '{file_path}':\n\n{response_text}"

    except Exception as e:
        return f"Sampling failed: {e}"


# Server Personas
@mcp.prompt("code_doctor_persona")
def code_doctor_prompt() -> str:
    return "I am a code doctor. I check for syntax errors and provide source code for specific functions."


if __name__ == "__main__":
    print("🏥 Code Doctor Server running on http://localhost:8001")
    mcp.run(transport="sse", port=8001)
