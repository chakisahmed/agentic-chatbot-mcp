# Agentic Chatbot MCP

A powerful AI assistant application built with the **Model Context Protocol (MCP)**, featuring a modern **Next.js** frontend and a robust **Python** backend. This project demonstrates how to build agentic workflows, integrate various tools (File System, GitHub, etc.), and provide a seamless chat experience.

![Project Status](https://img.shields.io/badge/status-active-success.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## 🌟 Features

- **Agentic Workflow**: Intelligent task breakdown and execution using DeepSeek models.
- **Model Context Protocol (MCP)**: Standardized way to connect AI models to external tools and data.
- **Rich Toolset**:
  - 📂 **File Explorer**: Read, write, and list files securely.
  - 🐙 **GitHub Integration**: Search repositories and view file content.
  - 🌐 **Web Browser**: Fetch and process web content.
  - 🛠️ **Code Tools**: Analysis and manipulation utilities.
  - 💾 **SQLite & Local RAG**: Data persistence and retrieval augmented generation.
- **Modern UI**:
  - Built with **Next.js 14** & **Tailwind CSS**.
  - Real-time streaming responses.
  - Syntax highlighting for code blocks.
  - Interactive file viewer and debug drawer.

## 🏗️ Architecture

The project is organized as a monorepo with two main components:

- **`mcp-learning/` (Backend)**:
  - Python-based MCP servers and clients.
  - WebSocket API server for frontend communication.
  - Agent supervisor and tool implementations.
  
- **`mcp-ui/` (Frontend)**:
  - React/Next.js application.
  - Chat interface with tool invocation visualization.
  - Client-side MCP hooks and state management.

### System Diagram

```mermaid
graph TD
    Client[Next.js Frontend] <-->|WebSocket| WSS[WebSocket Server]
    WSS -->|Message| Supervisor[Agent Supervisor]
    Supervisor -->|Plan| Router[Tool Router]
    
    subgraph "MCP Servers"
        Router <--> FS[File System]
        Router <--> GH[GitHub]
        Router <--> Browser[Browser Puppet]
        Router <--> RAG[Local RAG]
        Router <--> SQLite[SQLite Explorer]
    end

    Supervisor -->|Response| WSS
```

## 📸 Screenshots

| Chat Interface | File Explorer |
|:---:|:---:|
| ![Chat Interface](https://via.placeholder.com/600x400?text=Chat+Interface+Screenshot) | ![File Explorer](https://via.placeholder.com/600x400?text=File+Explorer+Screenshot) |

| Debug Drawer | Tool Execution |
|:---:|:---:|
| ![Debug Drawer](https://via.placeholder.com/600x400?text=Debug+Drawer+Screenshot) | ![Tool Execution](https://via.placeholder.com/600x400?text=Tool+Execution+Screenshot) |

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** & **npm**
- **Git**

### 1. Clone the Repository

```bash
git clone https://github.com/chakisahmed/agentic-chatbot-mcp.git
cd agentic-chatbot-mcp
```

### 2. Backend Setup (`mcp-learning`)

Navigate to the backend directory and set up the Python environment:

```bash
cd mcp-learning

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# Windows:
.\venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**Configuration**:
Create a `.env` file in `mcp-learning/` with your API keys:
```env
DEEPSEEK_API_KEY=your_key_here
GITHUB_TOKEN=your_token_here (optional)
```

### 3. Frontend Setup (`mcp-ui`)

Navigate to the frontend directory and install dependencies:

```bash
cd ../mcp-ui

# Install Node modules
npm install
```

**Configuration**:
Create a `.env.local` file in `mcp-ui/`:
```env
NEXT_PUBLIC_API_URL=ws://localhost:8000/ws
```

## 🏃‍♂️ Running the Application

### Start the Backend Server

From the `mcp-learning` directory:

```bash
python -m ws_server.api_server
```
*The WebSocket server will start on `ws://localhost:8000`.*

### Start the Frontend Client

From the `mcp-ui` directory:

```bash
npm run dev
```
*Access the application at `http://localhost:3000`.*

## 📚 Documentation

- **MCP Tools**: Detailed in `mcp-learning/servers/`
- **Agent Logic**: See `mcp-learning/clients/agent_supervisor.py`
- **UI Components**: Located in `mcp-ui/src/components/`

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

## 📄 License

This project is licensed under the MIT License.
