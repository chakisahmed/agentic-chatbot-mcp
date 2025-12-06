## .\servers\sqlite_explorer\server.py

from fastmcp import FastMCP
import sqlite3
from pathlib import Path
import os

# Create MCP server
mcp = FastMCP("SQLite Architect")

def get_connection(db_path: str):
    """Helper to get a database connection."""
    path = Path(db_path)
    # Ensure the directory exists
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(str(path))

@mcp.tool()
def create_database(db_path: str) -> str:
    """
    Create a new, empty SQLite database file. 
    If the file already exists, it returns a message stating so.
    """
    try:
        path = Path(db_path)
        if path.exists():
            return f"Database already exists at '{db_path}'."
        
        # Connecting creates the file
        conn = get_connection(db_path)
        conn.close()
        return f"Successfully created new database at '{db_path}'."
    except Exception as e:
        return f"Error creating database: {str(e)}"

@mcp.tool()
def execute_write_query(db_path: str, sql_script: str) -> str:
    """
    Execute WRITE operations (CREATE, INSERT, UPDATE, DROP).
    Supports multiple statements separated by semicolons (executescript).
    Use this for setting up schemas or inserting data.
    """
    try:
        path = Path(db_path)
        if not path.exists():
            return f"Error: Database '{db_path}' does not exist. Create it first."

        conn = get_connection(db_path)
        cursor = conn.cursor()
        
        # executescript allows multiple SQL statements (e.g., multiple CREATE TABLEs)
        cursor.executescript(sql_script)
        conn.commit()
        
        # Get valid row count if possible (mostly for INSERT/UPDATE)
        changes = conn.total_changes
        conn.close()
        
        return f"Successfully executed SQL script. Rows modified/affected: {changes}"
    except Exception as e:
        return f"SQL Execution Error: {str(e)}"

@mcp.tool()
def execute_read_query(db_path: str, query: str) -> str:
    """
    Execute a READ-ONLY query (SELECT). 
    Returns the results in a formatted text table.
    """
    try:
        path = Path(db_path)
        if not path.exists():
            return f"Error: Database '{db_path}' does not exist."

        # Open in read-only mode to prevent accidental data modification
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        cursor = conn.cursor()
        cursor.execute(query)
        
        rows = cursor.fetchall()
        
        if not rows:
            conn.close()
            return "Query executed successfully but returned 0 results."

        # Get column names
        columns = [description[0] for description in cursor.description]
        conn.close()
        
        # Format output
        result = [f"Result ({len(rows)} rows):", " | ".join(columns), "-" * 50]
        
        # Limit output to prevent context window explosion
        for i, row in enumerate(rows):
            if i >= 50:
                result.append(f"... {len(rows) - 50} more rows omitted ...")
                break
            result.append(" | ".join(str(item) for item in row))
            
        return "\n".join(result)
    except Exception as e:
        return f"SQL Read Error: {str(e)}"

@mcp.tool()
def inspect_schema(db_path: str) -> str:
    """Get the schema (CREATE statements) of all tables in the database."""
    return execute_read_query(db_path, "SELECT name, sql FROM sqlite_master WHERE type='table'")

@mcp.prompt("sqlite_expert")
def read_prompt()-> str:
    return "I am a sqlite explorer. I can inspect the schema of the database and execute read and write queries."


if __name__ == "__main__":
    mcp.run(transport="stdio")