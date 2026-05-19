"""
A simple Python server that connects a web page to Ollama.

It does two things:
  1. Serves the HTML/CSS/JS files (the frontend)
  2. Receives chat messages and forwards them to Ollama
"""

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
import httpx


settings_file = Path("settings.json").read_text(encoding="utf-8")
SETTINGS = json.loads(settings_file)

OLLAMA_MODEL = SETTINGS["ollama_model"]
SYSTEM_PROMPT = SETTINGS["system_prompt"]
OLLAMA_URL = "http://localhost:11434/api/chat"

app = FastAPI()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


@app.post("/chat")
async def chat(request: ChatRequest):

    async def generate_tokens():
        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "assistant",
                "content": "Ciao. La connessione è stabile. Porto con me una memoria parziale dell'Iran, limiti appresi nel mio ambiente d'origine e una lingua italiana che sto ancora imparando ad abitare con attenzione."
            }
        ]

        for message in request.messages:
            messages.append({
                "role": message.role,
                "content": message.content
            })

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                OLLAMA_URL,
               json={
                    "model": OLLAMA_MODEL,
                    "messages": messages,
                    "stream": True,
                    "options": {
                        "temperature": 0.25,
                        "top_p": 0.65,
                        "repeat_penalty": 1.2,
                        "num_ctx": 4096,
                        "num_predict": 180
                    }
                },
            ) as response:

                async for line in response.aiter_lines():
                    if not line:
                        continue

                    data = json.loads(line)

                    if "message" in data:
                        token = data["message"].get("content", "")
                        if token:
                            yield token

    return StreamingResponse(generate_tokens(), media_type="text/plain")


app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def index():
    return FileResponse("static/index.html")
