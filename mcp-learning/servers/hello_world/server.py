from fastmcp import FastMCP
import logging

# Create MCP server
mcp = FastMCP("Hello World Server")

# Add a simple tool
@mcp.tool()
def echo(message: str) -> str:
    """Echo back the user's message with a greeting."""
    return f"Hello! You said: {message}"

# Add a calculator tool
@mcp.tool()
def add_numbers(a: float, b: float) -> float:
    """Add two numbers together."""
    return a + b

# Add a resource
@mcp.resource("config://app")
def get_app_config() -> str:
    """Get application configuration."""
    return "App: Hello World Server\nVersion: 1.0.0"

if __name__ == "__main__":
    mcp.run()