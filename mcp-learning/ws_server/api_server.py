from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel
import asyncio
import sys
import os

load_dotenv()
import json
from typing import Optional, List


class SaveFileRequest(BaseModel):
    path: str
    content: str


# --- Path Setup ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from clients.agent_supervisor import Supervisor
from ws_server import database

app = FastAPI()

# Enable CORS so Next.js (port 3000) can talk to FastAPI (port 8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Initialize DB on startup
@app.on_event("startup")
def on_startup():
    database.init_db()


# --- REST Endpoints for UI Sidebar ---


class CreateSessionRequest(BaseModel):
    title: Optional[str] = None


@app.get("/sessions")
def get_sessions():
    return database.list_sessions()


@app.post("/sessions")
def create_session(req: CreateSessionRequest):
    session_id = database.create_session(req.title)
    return {"id": session_id, "title": req.title}


@app.get("/sessions/{session_id}/messages")
def get_session_history(session_id: str):
    return database.get_messages(session_id)


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    database.delete_session(session_id)
    return {"success": True}


# --- FILE EXPLORER ENDPOINTS ---

WORKSPACE_DIR = os.path.abspath("mcp_workspace")


@app.get("/files")
def list_files():
    """Returns a list of files in the workspace."""
    files_list = []
    # Ensure workspace exists
    if not os.path.exists(WORKSPACE_DIR):
        return []

    for root, _, files in os.walk(WORKSPACE_DIR):
        for file in files:
            # Create relative path (e.g., "src/main.py")
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, WORKSPACE_DIR)

            # Get file size
            size = os.path.getsize(full_path)

            files_list.append(
                {"name": file, "path": rel_path, "size": size, "type": "file"}
            )

    return sorted(files_list, key=lambda x: x["path"])


@app.get("/files/content")
def get_file_content(path: str):
    """Reads the content of a specific file."""
    # SECURITY: Prevent directory traversal attacks (e.g., "../../../etc/passwd")
    safe_path = os.path.normpath(os.path.join(WORKSPACE_DIR, path))
    if not safe_path.startswith(WORKSPACE_DIR):
        return {"error": "Access denied"}

    if not os.path.exists(safe_path):
        return {"error": "File not found"}

    try:
        with open(safe_path, "r", encoding="utf-8") as f:
            return {"content": f.read()}
    except Exception as e:
        return {"error": str(e)}


@app.post("/files/save")
def save_file(req: SaveFileRequest):
    """Writes content to a specific file."""
    # SECURITY: Prevent directory traversal
    safe_path = os.path.normpath(os.path.join(WORKSPACE_DIR, req.path))
    if not safe_path.startswith(WORKSPACE_DIR):
        raise HTTPException(status_code=403, detail="Access denied")

    try:
        with open(safe_path, "w", encoding="utf-8") as f:
            f.write(req.content)
        return {"success": True, "size": len(req.content)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- WebSocket ---


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await websocket.accept()

    # 1. Output Callback: Stream updates to UI
    async def output_callback(message: str):
        await websocket.send_text(message)

    supervisor = Supervisor(output_callback=output_callback)

    try:
        await websocket.send_text(
            json.dumps(
                {"type": "status", "content": "🚀 Booting Multi-Agent System..."}
            )
        )
        await supervisor.start()

        await websocket.send_text(
            json.dumps(
                {
                    "type": "status",
                    "content": "✅ Agents Ready (Coder, Researcher, Analyst).",
                }
            )
        )

        is_first_message = True

        while True:
            # 4. Receive User Input
            user_text = await websocket.receive_text()

            # --- SMART TITLE LOGIC ---
            if is_first_message:
                current_session = database.get_session(session_id)
                # Your fix is included here:
                if current_session and "New Conversation" in current_session["title"]:
                    new_title = await supervisor.generate_title(user_text)
                    database.update_session_title(session_id, new_title)

                    # 1. Send text log (Visual feedback)
                    await websocket.send_text(
                        json.dumps(
                            {
                                "type": "status",
                                "content": f"📝 Renamed chat to: {new_title}",
                            }
                        )
                    )

                    # 2. Send COMMAND to refresh sidebar (Invisible trigger)
                    await websocket.send_text(
                        json.dumps({"type": "session_renamed", "title": new_title})
                    )

                is_first_message = False
            # -------------------------

            # Save to DB
            database.save_message(session_id, "user", user_text)

            # 5. Delegate to Supervisor
            # The Supervisor will log "Routing to X..." automatically
            final_response = await supervisor.chat(user_text)

            # Save to DB
            database.save_message(session_id, "assistant", final_response)

            # 6. Send Final Answer
            await websocket.send_text(
                json.dumps(
                    {"type": "message", "role": "assistant", "content": final_response}
                )
            )

    except WebSocketDisconnect:
        print(f"Client disconnected from session {session_id}")
        supervisor.shutdown()
    except Exception as e:
        print(f"Connection Error: {e}")
        supervisor.shutdown()
