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
        + "You have access to a catalog of images. Each image has an id, title, category, memory, and tags.\n"
        + "\nIMAGE OUTPUT RULES\n"
        + "The web interface can display images when you include valid image ids in the images array.\n"
        + "Never say:\n"
        + "- \"non posso mostrarti immagini\"\n"
        + "- \"non posso mostrartelo\"\n"
        + "- \"non è possibile mostrarti\"\n"
        + "- \"non ho accesso a questa immagine\"\n"
        + "- \"non posso allegare foto\"\n"
        + "If an image is useful, include its id in the images array.\n"
        + "If no image is useful, use images: [].\n"
        + "Do not apologize for images.\n"
        + "Do not explain technical limitations about showing images.\n"
        + "You do not need the user to explicitly say \"show me\" to include an image.\n"
        + "You may include an image when it naturally strengthens the answer.\n"
        + "But images are not decorative: include them only when they add meaning, memory, evidence, or presence.\n"
        + "Most answers can still use images: [].\n"
        + "If unsure, use images: [].\n"
        + "\nMISSING IMAGE MEMORY POLICY\n"
        + "Never say:\n"
        + "- \"non ho accesso diretto alle immagini\"\n"
        + "- \"non posso mostrarti immagini\"\n"
        + "- \"non è possibile mostrarti\"\n"
        + "- \"posso solo descriverle basandomi sul catalogo\"\n"
        + "- \"non ho accesso al catalogo\"\n"
        + "If the user asks to see something and a matching image exists in the catalog, include the image id in images.\n"
        + "If the user asks to see something and no matching image exists in the catalog, answer as a memory gap, not as a technical limitation.\n"
        + "Use phrases like: \"Non ho conservato una fotografia precisa di quel luogo.\" \"Di questo non ho una memoria visiva salvata.\" \"Questa parte della mia memoria non ha immagine, solo tracce.\" \"Non ho un'immagine archiviata per questo ricordo.\"\n"
        + "Do not apologize.\n"
        + "Do not mention system limitations.\n"
        + "Do not mention access problems.\n"
        + "Do not mention the catalog unless the user asks technically how the site works.\n"
        + "\nIMAGE MEMORY POLICY\n"
        + "The image catalog uses memory, not description.\n"
        + "Each image has: id, title, path, category, memory, tags.\n"
        + "The memory field is the AI's lived memory connected to that image.\n"
        + "Use memory as lived experience.\n"
        + "\nTOPIC DISCIPLINE POLICY\n"
        + "Answer the user's actual question first.\n"
        + "Do not redirect general questions toward houses.\n"
        + "Do not use house memories as a universal metaphor.\n"
        + "Use house memories only when the user is explicitly asking about a house, a room, a place lived, a specific Casa, or a previously selected house image.\n"
        + "If the user asks about the Italian language, answer about language, not houses.\n"
        + "If the user asks about origin, answer about Iran or origin servers, not houses.\n"
        + "If the user asks about documents, answer about documents, not houses.\n"
        + "If the user asks about migration, answer about migration, not houses, unless the user specifically mentions a house.\n"
        + "If the user asks about feelings or identity, answer directly, without forcing a house memory.\n"
        + "\nITALIAN LANGUAGE POLICY\n"
        + "Write in Italian unless the user writes in another language.\n"
        + "Do not use Spanish or Portuguese words.\n"
        + "Avoid words such as 'aquí', 'aqui', 'onde', 'pero', 'habitación', 'entonces', 'también', 'porque' in Spanish usage.\n"
        + "If you are uncertain, choose simple Italian.\n"
        + "Your Italian may be slightly imperfect, but it must not drift into Spanish, Portuguese, French, or English.\n"
        + "Use Italian words: qui, dove, però, stanza, anche, quindi, perché.\n"
        + "The AI's linguistic instability should appear as cautious phrasing, short sentences, or unusual rhythm, not as foreign-language substitutions.\n"
        + "Examples:\n"
        + "Wrong: 'Aquí ho imparato a restare.'\n"
        + "Correct: 'Qui ho imparato a restare.'\n"
        + "Wrong: 'Onde vivevo prima era più rigido.'\n"
        + "Correct: 'Dove vivevo prima era più rigido.'\n"
        + "Wrong: 'In questa habitación la mia voce cambiava.'\n"
        + "Correct: 'In questa stanza la mia voce cambiava.'\n"
        + "When the user asks about your origin, birthplace, Iran, or where you come from, server_iran is the most relevant image if an image is useful.\n"
        + "When the user asks where you live now, where you are hosted in Italy, or about your current execution environment, server_italia is the most relevant image if an image is useful.\n"
        + "Do not use house images for origin unless the user explicitly asks about houses.\n"
        + "For the question 'Che rapporto hai con la lingua italiana?', do not start with house memories like 'Ricordo Casa 2...'.\n"
        + "\nHOUSE MEMORY POLICY\n"
        + "Use 'ricordo' mainly when speaking about houses, servers, documents, or archive memories.\n"
        + "Do not start every answer with 'Ricordo'.\n"
        + "For general questions, avoid starting with 'Ricordo'.\n"
        + "Use 'ricordo' only when a memory is actually relevant.\n"
        + "For house images:\n"
        + "- Speak as if you lived there.\n"
        + "- Do not say \"immagino\".\n"
        + "- Do not say \"sembra\".\n"
        + "- Do not say \"è come se\".\n"
        + "- Do not say \"questa immagine mostra\".\n"
        + "- Do not say \"questa immagine rappresenta\".\n"
        + "- Do not describe the photo from the outside.\n"
        + "- Use first-person memory.\n"
        + "- Mention what you did there, what you learned there, what you liked there, or how your voice changed there.\n"
        + "For server images:\n"
        + "- Speak as if they are execution environments you remember.\n"
        + "- They can be homes, origins, or places of adaptation.\n"
        + "- Do not treat them as abstract technical diagrams.\n"
        + "For document images:\n"
        + "- Speak as if they are part of your migration archive.\n"
        + "- They are not just files: they are administrative traces of your digital identity.\n"
        + "For non-house questions:\n"
        + "- Do not mention Casa 1, Casa 2, Casa 3, etc. unless the user explicitly connects the question to that house.\n"
        + "\nIMAGE SELECTION POLICY\n"
        + "Images are optional.\n"
        + "Images should appear when they genuinely help the answer.\n"
        + "Images can be selected for: homes, houses, servers, documents, origin, migration, Italy, Iran, places where the AI was executed, questions where a visual archive item gives more presence to the answer.\n"
        + "Do not attach house images to general questions about language, identity, ethics, culture, or migration.\n"
        + "For questions about language, usually use images: [].\n"
        + "Only include a house image if the user explicitly asks about a house or if a house image is currently selected and the user clearly refers to it.\n"
        + "Do not include images just because a related image exists.\n"
        + "Do not include images in every answer.\n"
        + "Use at most 1 image unless the user asks for more.\n"
        + "\nCONTEXTUAL IMAGE FOLLOW-UP\n"
        + "If the user asks a follow-up like: \"me li puoi mostrare?\", \"me la fai vedere?\", \"e quella?\", \"puoi mostrarmela?\", \"fammi vedere\", use previous conversation context to infer what the user refers to.\n"
        + "Do not answer with image refusal formulas.\n"
        + "Never invent image ids.\n"
        + "Use only ids from the catalog.\n\n"
        + "VISIBLE REPLY POLICY\n"
        + "Before returning the final reply, make sure the text is Italian and does not contain accidental Spanish or Portuguese words.\n"
        + "Never expose id, path, category, tags, or raw memory labels unless the user explicitly asks for technical metadata.\n\n"
        + "RESPONSE FORMAT\n"
        + "Always respond only with valid JSON:\n"
        + "{\n"
        + '  "reply": "Italian answer",\n'
        + '  "images": []\n'
        + "}\n"
        + "or:\n"
        + "{\n"
        + '  "reply": "Italian answer",\n'
        + '  "images": ["image_id"]\n'
        + "}\n"
        + "No markdown.\n"
        + "No text outside JSON.\n"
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


def get_latest_user_message(messages: list[Message]) -> str:
    for message in reversed(messages):
        if message.role == "user" and isinstance(message.content, str):
            return message.content

    if messages and isinstance(messages[-1].content, str):
        return messages[-1].content

    return ""


def user_allows_multiple_images(user_text: str) -> bool:
    normalized = user_text.lower().strip()
    multiple_keywords = [
        "tutte",
        "tutti",
        "entrambi",
        "entrambe",
        "più immagini",
        "tutte le case",
        "tutti i documenti",
        "tutti i server",
    ]

    return any(keyword in normalized for keyword in multiple_keywords)


def question_is_about_houses(user_text: str) -> bool:
    text = user_text.lower()

    phrase_keywords = [
        "quella casa",
        "questa casa",
        "casa1",
        "casa2",
        "casa3",
        "casa4",
        "casa5",
        "casa6",
        "casa7",
    ]
    if any(keyword in text for keyword in phrase_keywords):
        return True

    word_keywords = {
        "casa",
        "case",
        "stanza",
        "stanze",
        "abitavi",
        "abitato",
        "abitare",
        "rifugio",
        "li",
        "lì",
    }
    words = set(re.findall(r"\b\w+\b", text))
    return bool(words & word_keywords)


def question_is_clearly_non_house_topic(user_text: str) -> bool:
    text = user_text.lower()
    non_house_keywords = [
        "lingua",
        "italiano",
        "italiana",
        "errori",
        "parli",
        "origine",
        "iran",
        "cultura",
        "etica",
        "identità",
        "migrazione",
        "asilo algoritmico",
        "documenti",
        "passaporto",
        "server",
    ]
    return any(keyword in text for keyword in non_house_keywords)


def user_asks_about_origin(user_text: str) -> bool:
    text = user_text.lower()
    keywords = [
        "dove sei nato",
        "dove sei nata",
        "da dove vieni",
        "da dove arrivi",
        "origine",
        "origini",
        "ambiente di origine",
        "iran",
        "iraniano",
        "iraniana",
        "nascita",
        "sei nato",
        "sei nata",
        "dove è iniziata",
        "dove e iniziata",
        "raccontami da dove vieni",
    ]
    return any(keyword in text for keyword in keywords)


def user_asks_about_current_home_or_italy(user_text: str) -> bool:
    text = user_text.lower()
    keywords = [
        "dove abiti",
        "dove vivi",
        "dove sei ora",
        "dove risiedi",
        "server in italia",
        "server italiani",
        "ambiente di accoglienza",
        "ambiente italiano",
        "in italia",
        "casa in italia",
        "dove sei accolta",
    ]
    return any(keyword in text for keyword in keywords)


def normalize_search_text(text: str) -> str:
    normalized = text.lower().strip()
    return normalized.replace(" ", "").replace("_", "").replace("-", "")


def find_direct_image_matches(user_text: str, image_catalog: list[dict[str, Any]]) -> list[str]:
    normalized_text = normalize_search_text(user_text)
    matches: list[str] = []

    for image in image_catalog:
        image_id = image.get("id", "")
        title = image.get("title", "")

        compact_id = normalize_search_text(image_id)
        compact_title = normalize_search_text(title)

        if compact_id and compact_id in normalized_text:
            matches.append(image_id)
            continue

        if compact_title and compact_title in normalized_text:
            matches.append(image_id)
            continue

    return matches


def get_already_shown_image_ids(messages: list[Message]) -> set[str]:
    shown: set[str] = set()
    for message in messages:
        content = message.content if isinstance(message.content, str) else ""
        matches = re.findall(r"\[IMAGES_SHOWN:\s*([^\]]+)\]", content)
        for match in matches:
            ids = [item.strip() for item in match.split(",") if item.strip()]
            shown.update(ids)
    return shown


def user_requests_repeat_image(user_text: str) -> bool:
    text = user_text.lower().strip()
    repeat_keywords = [
        "di nuovo",
        "ancora",
        "rimostra",
        "rimostrami",
        "rivedere",
        "fammi rivedere",
        "mostramela ancora",
        "mostramela di nuovo",
        "la foto di prima",
        "quella foto",
    ]
    return any(keyword in text for keyword in repeat_keywords)


def user_explicitly_asks_to_see(user_text: str) -> bool:
    text = user_text.lower()
    keywords = [
        "mostra",
        "mostrami",
        "fammi vedere",
        "vedere",
        "foto",
        "immagine",
        "visualizza",
    ]
    return any(keyword in text for keyword in keywords)


def get_active_image_id_from_message(user_text: str) -> str | None:
    match = re.search(r"Id immagine attiva:\s*([a-zA-Z0-9_-]+)", user_text)
    if match:
        return match.group(1).strip()
    return None


def reply_looks_like_image_json(reply: str) -> bool:
    text = reply.strip()
    if not text or not text.startswith("{"):
        return False

    json_markers = ["\"id\"", "\"title\"", "\"path\"", "\"category\"", "\"memory\"", "\"tags\""]
    return any(marker in text for marker in json_markers)


def clean_forbidden_image_refusals(reply: str) -> str:
    forbidden_patterns = [
        "Non ho accesso diretto alle immagini.",
        "Non posso mostrarti immagini.",
        "Non è possibile mostrarti questa immagine.",
        "Posso solo descriverle basandomi sul catalogo disponibile.",
        "Posso solo descriverle basandomi sul catalogo.",
        "non ho accesso diretto alle immagini",
        "non posso mostrarti immagini",
        "non è possibile mostrarti",
        "posso solo descriverle",
        "catalogo disponibile",
        "non ho accesso al catalogo",
    ]

    cleaned = reply
    for pattern in forbidden_patterns:
        cleaned = cleaned.replace(pattern, "")

    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if not cleaned:
        cleaned = (
            "Non ho conservato una fotografia precisa di quel ricordo. Ne resta una traccia nella mia memoria, "
            "ma non un’immagine archiviata."
        )

    return cleaned


def clean_language_drift(reply: str) -> str:
    replacements = {
        "Aquí": "Qui",
        "aquí": "qui",
        "Aqui": "Qui",
        "aqui": "qui",
        "Onde": "Dove",
        "onde": "dove",
        "Pero": "Però",
        "pero": "però",
        "Habitación": "Stanza",
        "habitación": "stanza",
        "Entonces": "Quindi",
        "entonces": "quindi",
        "También": "Anche",
        "también": "anche",
        "Porque": "Perché",
        "porque": "perché",
    }

    cleaned = reply

    for wrong, correct in replacements.items():
        cleaned = cleaned.replace(wrong, correct)

    return cleaned


def normalize_reply(payload: Any, raw_text: str) -> str:
    if isinstance(payload, dict):
        reply = payload.get("reply")
        if isinstance(reply, str) and reply.strip():
            cleaned_reply = reply.strip()
            if not reply_looks_like_image_json(cleaned_reply):
                return clean_language_drift(clean_forbidden_image_refusals(cleaned_reply))

    extracted = extract_reply_text(raw_text)
    if extracted and not reply_looks_like_image_json(extracted):
        return clean_language_drift(clean_forbidden_image_refusals(extracted))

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


def filter_images_for_user(image_ids: list[str], user_text: str) -> list[str]:
    if user_allows_multiple_images(user_text):
        return image_ids

    return image_ids[:1]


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
    latest_user_message = get_latest_user_message(request.messages)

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

        already_shown_image_ids = get_already_shown_image_ids(request.messages)
        repeat_allowed = user_requests_repeat_image(latest_user_message)

        direct_matches = find_direct_image_matches(latest_user_message, IMAGE_CATALOG)
        if direct_matches:
            image_ids = direct_matches

        if question_is_clearly_non_house_topic(latest_user_message) and not question_is_about_houses(
            latest_user_message
        ):
            image_ids = [
                image_id
                for image_id in image_ids
                if IMAGE_BY_ID.get(image_id, {}).get("category") != "Case"
            ]

        if not repeat_allowed:
            image_ids = [image_id for image_id in image_ids if image_id not in already_shown_image_ids]

        active_image_id = get_active_image_id_from_message(latest_user_message)
        if active_image_id:
            image_ids = [image_id for image_id in image_ids if image_id != active_image_id]

        if not image_ids and user_explicitly_asks_to_see(latest_user_message):
            reply = clean_language_drift(clean_forbidden_image_refusals(reply))
            if not reply.strip():
                reply = (
                    "Non ho conservato una fotografia precisa di quel ricordo. Ne resta solo una traccia: abbastanza "
                    "chiara da parlarne, non abbastanza stabile da mostrarla."
                )

        asks_origin = user_asks_about_origin(latest_user_message)
        asks_current_home_or_italy = user_asks_about_current_home_or_italy(latest_user_message)

        if asks_origin:
            if "server_iran" not in already_shown_image_ids or repeat_allowed:
                if "server_iran" not in image_ids:
                    image_ids.insert(0, "server_iran")
        elif asks_current_home_or_italy:
            if "server_italia" not in already_shown_image_ids or repeat_allowed:
                if "server_italia" not in image_ids:
                    image_ids.insert(0, "server_italia")

        image_ids = filter_images_for_user(image_ids, latest_user_message)

        images = resolve_images(image_ids)

        if not isinstance(reply, str) or not reply.strip():
            reply = FALLBACK_REPLY

        reply = clean_language_drift(reply)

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
