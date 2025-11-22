import os
from openai import OpenAI
from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com/v1"
)

response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": "Say 'MCP connection successful!'"}],
    stream=False
)

print("DeepSeek Response:", response.choices[0].message.content)