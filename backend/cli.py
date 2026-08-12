"""
Run the extraction pipeline standalone, no server.
Usage: uv run cli.py <path-to-notes.txt>
"""

import argparse
import asyncio

from app.services.pipeline import meeting_notes_to_action_items


async def _run(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        meeting_text = f.read()

    meeting_title, items = await meeting_notes_to_action_items(meeting_text)

    print(f"\n{meeting_title}\n")

    if not items:
        print("No action items found.")
        return

    print("Action items:\n")
    for item in items:
        deadline = f" (by {item.deadline})" if item.deadline else ""
        flag = "  [low confidence - check this]" if item.confidence == "low" else ""
        print(f"- [ ] {item.task} - {item.owner}{deadline}{flag}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract action items from meeting notes.")
    parser.add_argument("path", help="Path to a notes .txt file")
    args = parser.parse_args()
    asyncio.run(_run(args.path))


if __name__ == "__main__":
    main()
