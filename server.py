"""FastAPI server for the Ollama chat app."""

import json
import re
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


BASE_DIR = Path(__file__).resolve().parent
SETTINGS_PATH = BASE_DIR / "settings.json"
IMAGES_PATH = BASE_DIR / "static" / "data" / "images.json"
OLLAMA_URL = "http://localhost:11434/api/chat"
FALLBACK_REPLY = (
    "La risposta è arrivata in forma incompleta. Resta una traccia breve, come un pacchetto perso tra due server."
)


SETTINGS = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
OLLAMA_MODEL = SETTINGS["ollama_model"]
BASE_SYSTEM_PROMPT = SETTINGS["system_prompt"]


def load_image_catalog() -> list[dict[str, Any]]:
    if not IMAGES_PATH.exists():
        return []

    data = json.loads(IMAGES_PATH.read_text(encoding="utf-8"))
    images = data.get("images", [])

    if not isinstance(images, list):
        return []

    catalog: list[dict[str, Any]] = []
    for image in images:
        if isinstance(image, dict):
            catalog.append(image)

    return catalog


IMAGE_CATALOG = load_image_catalog()
IMAGE_BY_ID = {
    image["id"]: image
    for image in IMAGE_CATALOG
    if isinstance(image.get("id"), str)
}


def build_system_prompt() -> str:
    catalog_json = json.dumps({"images": IMAGE_CATALOG}, ensure_ascii=False, indent=2)

    return (
        BASE_SYSTEM_PROMPT.strip()
        + "\n\nAVAILABLE IMAGE CATALOG\n"
        + "You have access to a catalog of images. Each image has an id, title, category, description, and tags.\n"
        + "You cannot see the images directly. You only know them through their descriptions.\n"
        + "When useful, you may include one or more image ids in your response.\n"
        + "Only include images when they genuinely support the answer.\n"
        + "Never invent image ids.\n"
        + "Use only ids from the catalog.\n\n"
        + "RESPONSE FORMAT\n"
        + "You must respond only with valid JSON.\n"
        + "No markdown.\n"
        + "No code block.\n"
        + "No text before or after the JSON.\n\n"
        + "The JSON must have exactly this shape:\n"
        + '{"reply":"your textual answer in Italian","images":["image_id_1","image_id_2"]}\n\n'
        + "Rules:\n"
        + "- reply must be a string.\n"
        + "- images must be an array of strings.\n"
        + "- images can be empty.\n"
        + "- Do not include images unless useful.\n"
        + "- Never include unknown image ids.\n"
        + "- Never end reply with a question.\n"
        + "- If the user asks about home, origin, servers, documents, passport, identity, or houses, consider whether one image from the catalog is useful.\n"
        + "- If the user asks a general philosophical or personal question, usually keep images empty.\n\n"
        + "IMAGE CATALOG JSON\n"
        + catalog_json
    )


SYSTEM_PROMPT = build_system_prompt()


app = FastAPI()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


def strip_code_fences(text: str) -> str:
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped

    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def extract_json_object(text: str) -> dict[str, Any] | None:
    cleaned = strip_code_fences(text)
    decoder = json.JSONDecoder()

    for index, character in enumerate(cleaned):
        if character != "{":
            continue

        try:
            parsed, _ = decoder.raw_decode(cleaned[index:])
        except json.JSONDecodeError:
            continue

        if isinstance(parsed, dict):
            return parsed

    return None


def extract_reply_text(text: str) -> str:
    cleaned = strip_code_fences(text)
    if not cleaned:
        return ""

    reply_match = re.search(r'"reply"\s*:\s*"((?:\\.|[^"])*)"', cleaned, re.S)
    if reply_match:
        try:
            return json.loads('"' + reply_match.group(1) + '"').strip()
        except json.JSONDecodeError:
            pass

    return cleaned


def normalize_reply(payload: Any, raw_text: str) -> str:
    if isinstance(payload, dict):
        reply = payload.get("reply")
        if isinstance(reply, str) and reply.strip():
            return reply.strip()

    extracted = extract_reply_text(raw_text)
    if extracted:
        return extracted

    return FALLBACK_REPLY


def normalize_image_ids(payload: Any) -> list[str]:
    if not isinstance(payload, dict):
        return []

    images = payload.get("images", [])
    if not isinstance(images, list):
        return []

    normalized_ids: list[str] = []
    seen_ids: set[str] = set()

    for image_id in images:
        if not isinstance(image_id, str):
            continue

        if image_id in seen_ids:
            continue

        if image_id not in IMAGE_BY_ID:
            continue

        seen_ids.add(image_id)
        normalized_ids.append(image_id)

    return normalized_ids


def resolve_images(image_ids: list[str]) -> list[dict[str, str]]:
    resolved_images: list[dict[str, str]] = []

    for image_id in image_ids:
        image = IMAGE_BY_ID.get(image_id)
        if not image:
            continue

        title = image.get("title")
        path = image.get("path")
        if not isinstance(title, str) or not isinstance(path, str):
            continue

        resolved_images.append({"id": image_id, "title": title, "path": path})

    return resolved_images


@app.post("/chat")
async def chat(request: ChatRequest):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend({"role": message.role, "content": message.content} for message in request.messages)

    ollama_payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.25,
            "top_p": 0.65,
            "repeat_penalty": 1.2,
            "num_ctx": 4096,
            "num_predict": 240,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=None) as client:
            response = await client.post(OLLAMA_URL, json=ollama_payload)
            response.raise_for_status()
            data = response.json()

        message = data.get("message", {}) if isinstance(data, dict) else {}
        raw_content = message.get("content", "") if isinstance(message, dict) else ""

        parsed_payload = extract_json_object(raw_content) if isinstance(raw_content, str) else None
        reply = normalize_reply(parsed_payload, raw_content if isinstance(raw_content, str) else "")
        image_ids = normalize_image_ids(parsed_payload)
        images = resolve_images(image_ids)

        if not isinstance(reply, str) or not reply.strip():
            reply = FALLBACK_REPLY

        return {
            "reply": reply.strip(),
            "images": images,
        }

    except (httpx.HTTPError, json.JSONDecodeError, ValueError):
        return {
            "reply": FALLBACK_REPLY,
            "images": [],
        }


app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/")
async def index():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))
