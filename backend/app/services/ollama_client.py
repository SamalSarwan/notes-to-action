import json

import httpx

from app.core.config import get_settings
from app.schemas.action_item import ActionItem

# Shared schema, passed as Ollama's `format` field to constrain generation.
#
# `deadline` is listed as required even though it's semantically optional
# (str | None). Ollama compiles `format` into a generation grammar, and when
# a field isn't required, small models take the cheap path and omit the key
# entirely instead of writing null. Making it required forces the key to
# always be present.
ACTION_ITEMS_SCHEMA = {
    "type": "object",
    "properties": {
        "meeting_title": {
            "type": "string",
            "description": "A short, descriptive title for this meeting based on its content, with the date "
            "appended after ' -- ' only if the notes state one, e.g. 'Q3 Launch Sync -- Aug 10' or "
            "'Sprint Planning' (no date mentioned)",
        },
        "action_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": "Concise, imperative phrasing of the task, e.g. 'Send updated pricing to client'",
                    },
                    "owner": {
                        "type": "string",
                        "description": "Name mentioned in the text, or 'unassigned' if no one is clearly responsible",
                    },
                    "deadline": {
                        "type": ["string", "null"],
                        "description": "Deadline as mentioned in the text (e.g. 'Friday', 'next week'), or null if none was stated",
                    },
                    "confidence": {
                        "type": "string",
                        "enum": ["high", "medium", "low"],
                        "description": "How explicit the commitment was in the source text",
                    },
                },
                "required": ["task", "owner", "deadline", "confidence"],
            },
        },
    },
    "required": ["meeting_title", "action_items"],
}


async def call_ollama(system: str, user_content: str) -> tuple[str, list[ActionItem]]:
    settings = get_settings()

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            settings.ollama_url,
            json={
                "model": settings.ollama_model,
                "stream": False,
                "format": ACTION_ITEMS_SCHEMA,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
            },
        )

    if response.is_error:
        raise RuntimeError(f"Ollama request failed: {response.status_code} {response.text}")

    data = response.json()
    content = json.loads(data["message"]["content"])
    meeting_title = content["meeting_title"]
    items = content["action_items"]

    # gemma3:1b sometimes types the word "null" instead of emitting a real null
    for item in items:
        if isinstance(item.get("deadline"), str) and item["deadline"].strip().lower() == "null":
            item["deadline"] = None

    return meeting_title, [ActionItem(**item) for item in items]
