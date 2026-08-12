"""
Meeting notes -> action items pipeline
---------------------------------------
Two-step pipeline:
  1) extract()  - pulls structured action items out of raw meeting text
  2) verify()   - reviews the extraction against the source text,
                   flags low-confidence guesses, catches obvious misses
"""

import json

from app.schemas.action_item import ActionItem
from app.services.ollama_client import call_ollama

EXTRACT_SYSTEM_PROMPT = """You extract action items from meeting notes or transcripts.

First, write a short, descriptive meeting_title summarizing what the meeting was about
(e.g. "Q3 Launch Sync", "Sprint Planning") — infer one from the content even if the notes
don't state a title explicitly. If the notes mention a date for the meeting, append it
after " -- ", as "Mon D" or "Mon D, YYYY" if a year is given (e.g. "Q3 Launch Sync -- Aug 10",
"Sprint Planning -- Sep 25, 2025"). Don't invent a date that isn't stated in the notes.

Then, for every actionable commitment or task mentioned, capture:
- task: a concise, imperative restatement (e.g. "Send updated pricing to client")
- owner: the person named as responsible, or "unassigned" if unclear
- deadline: the deadline as stated in the text, or null if none was given
- confidence: "high" if the commitment was explicit, "medium" if implied, "low" if you're inferring it

Rules:
- Only include items that are genuinely actionable commitments, not general discussion.
- Never invent an owner or deadline that isn't reasonably supported by the text.
- If nothing actionable was said, return an empty action_items array."""

VERIFY_SYSTEM_PROMPT = """You are reviewing a first-pass extraction of action items against the
original meeting notes.

Check for two things:
1. Any "medium" or "low" confidence item that isn't actually supported by the text - remove or fix it.
2. Any clear commitment in the text (phrases like "I'll", "can you", "by Friday", "let's make sure")
   that is missing from the list - add it.

Return the corrected, final action_items array. If the first pass was already correct, return it unchanged."""


async def extract(meeting_text: str) -> tuple[str, list[ActionItem]]:
    return await call_ollama(EXTRACT_SYSTEM_PROMPT, meeting_text)


async def verify(meeting_text: str, first_pass_items: list[ActionItem]) -> list[ActionItem]:
    first_pass_json = json.dumps([item.model_dump() for item in first_pass_items], indent=2)
    user_content = f"Original meeting notes:\n{meeting_text}\n\nFirst-pass extraction:\n{first_pass_json}"
    # verify()'s job is only correcting action items — the title from the
    # extract() first pass is kept as-is, so its own title guess is discarded.
    _, items = await call_ollama(VERIFY_SYSTEM_PROMPT, user_content)
    return items


async def meeting_notes_to_action_items(meeting_text: str) -> tuple[str, list[ActionItem]]:
    meeting_title, first_pass_items = await extract(meeting_text)
    final_items = await verify(meeting_text, first_pass_items)
    return meeting_title, final_items
