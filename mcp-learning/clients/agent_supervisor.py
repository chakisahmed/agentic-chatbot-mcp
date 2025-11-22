import os
import json
from openai import OpenAI
from clients.mcp_server_manager import MCPServerManager
from clients.deepseek_agent import DeepSeekAgent


class Supervisor:
    def __init__(self, output_callback):
        self.output_callback = output_callback
        self.client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1",
        )

        # 1. Initialize the Infrastructure (Servers)
        self.manager = MCPServerManager()
        # Register your servers here (same paths as before)
        self.manager.register_server(
            "code_wizard", ["python", "-m", "servers.code_wizard.server"]
        )
        self.manager.register_server(
            "file_explorer", ["python", "-m", "servers.file_explorer.server"]
        )
        self.manager.register_server(
            "local_rag", ["python", "-m", "servers.local_rag.server"]
        )
        self.manager.register_server(
            "sqlite", ["python", "-m", "servers.sqlite_explorer.server"]
        )
        self.manager.register_server(
            "browser_puppet", ["python", "-m", "servers.browser_puppet.server"]
        )
        self.manager.register_server(
            "github_explorer", ["python", "-m", "servers.github_explorer.server"]
        )
        # self.manager.register_server("code_doctor", ["python", "-m", "servers.code_doctor.server"])

        # 2. Define the Workers (Sub-Agents)
        self.workers = {
            "coder": DeepSeekAgent(
                name="Coder",
                allowed_tools=[
                    "execute_command",
                    "read_file",
                    "write_file",
                    "list_directory",
                    "make_folder",  # Don't forget this if you want it to make folders!
                ],
                system_instruction="""
You are an expert software engineer. 
CRITICAL RULES:
1. WORKSPACE: You are already inside the 'mcp_workspace' directory. 
   - DO NOT prefix paths with 'mcp_workspace/'. 
   - Just use 'my_script.py' or 'src/main.py'.
2. EFFICIENCY: When creating multiple files, you MUST execute all 'write_file' commands in a SINGLE turn (parallel tool calling).
3. SAFETY: Always check if a file exists before overwriting.
""",
                output_callback=output_callback,
            ),
            "researcher": DeepSeekAgent(
                name="Researcher",
                allowed_tools=["search_google", "read_url", "query_knowledge_base"],
                system_instruction="You are a researcher. You find information and summarize it.",
                output_callback=output_callback,
            ),
            "analyst": DeepSeekAgent(
                name="Analyst",
                allowed_tools=["query_db", "add"],
                system_instruction="You are a data analyst. You run SQL and perform calculations.",
                output_callback=output_callback,
            ),
        }

    async def generate_title(self, user_message: str) -> str:
        """Asks DeepSeek to summarize the conversation starter into a 3-5 word title."""
        try:
            prompt = f"""
            Summarize this user request into a short, punchy title (max 5 words).
            User Request: "{user_message}"
            
            Return JSON: {{"title": "The Title"}}
            """

            completion = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            data = json.loads(completion.choices[0].message.content)
            return data.get("title", "New Conversation")
        except Exception:
            return "New Conversation"

    async def start(self):
        """Boot up the system"""
        await self.manager.start_all()

    async def chat(self, user_message: str):
        # 1. Router Logic: Ask DeepSeek who should handle this
        router_prompt = """
        You are a Supervisor. Pick the best worker for the user's request.
        Workers:
        - 'coder': File manipulation, coding, command execution.
        - 'researcher': Web search, RAG, reading documentation.
        - 'analyst': SQL, Math.
        
        Return JSON: {"worker": "coder" | "researcher" | "analyst", "reason": "..."}
        """

        try:
            completion = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": router_prompt},
                    {"role": "user", "content": user_message},
                ],
                response_format={"type": "json_object"},
            )
            decision = json.loads(completion.choices[0].message.content)
            worker_name = decision.get("worker")

            if worker_name in self.workers:
                target_agent = self.workers[worker_name]
                await self.output_callback(
                    json.dumps(
                        {
                            "type": "status",
                            "content": f"🔀 Routing to {worker_name.upper()} Agent...",
                        }
                    )
                )

                # Delegate!
                return await target_agent.chat(user_message)
            else:
                return "Error: Supervisor got confused."

        except Exception as e:
            return f"Supervisor Error: {e}"

    def shutdown(self):
        self.manager.stop_all()
