# parser.py
import os
import json
from datetime import date
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

client = Anthropic()

EVENT_TOOL = {
    "name": "record_events",
    "description": "Record the calendar events found in OCR'd text.",
    "input_schema": {
        "type": "object",
        "properties": {
            "events": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "location": {"type": ["string", "null"]},
                        "notes": {
                            "type": ["string", "null"],
                            "description": "Extra event details, prep items, links, or agenda notes; null if none."
                        },
                        "start_date": {"type": "string", "description": "YYYY-MM-DD, or null if the page gives no date"},
                        "start_time": {"type": "string", "description": "HH:MM, 24h, or null if no time is given"},
                        "end_time": {"type": "string", "description": "HH:MM, 24h, or null if no end time is given"},
                        "recurrence": {
                            "type": ["object", "null"],
                            "properties": {
                                "days_of_week": {
                                    "type": "array",
                                    "items": {
                                        "type": "string",
                                        "enum": ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
                                    }
                                },
                                "until_date": {"type": "string", "description": "YYYY-MM-DD, last occurrence, or null if open-ended"}
                            },
                            "required": ["days_of_week", "until_date"]
                        },
                        "confidence": {"type": "string", "enum": ["high", "low"]},
                        "ambiguity_notes": {"type": ["string", "null"], "description": "why confidence is low: what was missing, unclear, or uncertain. Null if high. Not shown on the calendar event."}
                    },
                    "required": ["title", "start_date", "start_time", "end_time", "confidence"]
                }
            }
        },
        "required": ["events"]
    }
}


def parse_events(ocr_text):
    message = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=2048,
        tools=[EVENT_TOOL],
        tool_choice={"type": "tool", "name": "record_events"},
        messages=[{
            "role": "user",
            "content": (
                f"Today's date is {date.today().isoformat()}. Extract every "
                f"calendar event from this OCR'd text. The text came from a "
                f"photo, so ignore obvious OCR junk like stray characters "
                f"from the wrong alphabet. If something repeats weekly "
                f"(e.g. a class meeting MWF for a semester), fill in "
                f"`recurrence` with the days and the last date it occurs; "
                f"leave `recurrence` null for one-off events. Resolve "
                f"relative dates (\"next Tuesday\") from today's date, but "
                f"if the page doesn't state a date, time, end date, or "
                f"recurrence, use null (never guess) and mark the event "
                f"low confidence. Put extra details, prep items, or "
                f"instructions in `notes` (null if none). Flag anything "
                f"ambiguous (missing year, unclear AM/PM, illegible text) "
                f"with confidence \"low\" and explain why in "
                f"`ambiguity_notes`.\n\n"
                f"OCR text:\n{ocr_text}"
            )
        }]
    )
    tool_call = next(b for b in message.content if b.type == "tool_use")
    return tool_call.input["events"]


if __name__ == '__main__':
    import sys
    from vision import extract_text

    if len(sys.argv) < 2:
        sys.exit('usage: python parser.py <image file>')
    ocr_text = extract_text(os.path.abspath(sys.argv[1]))
    events = parse_events(ocr_text)
    print(json.dumps(events, indent=2))