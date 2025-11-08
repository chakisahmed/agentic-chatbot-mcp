# Use the official Python 3.12 image (Slim version)
FROM python:3.12-slim

WORKDIR /app

# --- FIX: Install Git (Required for github_explorer) ---
RUN apt-get update && \
    apt-get install -y git && \
    rm -rf /var/lib/apt/lists/*

# Copy the requirements file
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of your backend code
COPY . .

# Expose the port FastAPI runs on
EXPOSE 8000

# Command to run the server
CMD ["uvicorn", "ws_server.api_server:app", "--host", "0.0.0.0", "--port", "8000"]