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
                        "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                        "start_time": {"type": "string", "description": "HH:MM, 24h"},
                        "end_time": {"type": "string", "description": "HH:MM, 24h"},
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
                                "until_date": {"type": "string", "description": "YYYY-MM-DD, last occurrence"}
                            },
                            "required": ["days_of_week", "until_date"]
                        },
                        "confidence": {"type": "string", "enum": ["high", "low"]},
                        "ambiguity_notes": {"type": ["string", "null"]}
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
                f"calendar event from this OCR'd text. If something repeats "
                f"weekly (e.g. a class meeting MWF for a semester), fill in "
                f"`recurrence` with the days and the last date it occurs; "
                f"leave `recurrence` null for one-off events. Flag anything "
                f"ambiguous (missing year, unclear AM/PM, illegible text) "
                f"with confidence \"low\" and explain why in ambiguity_notes.\n\n"
                f"OCR text:\n{ocr_text}"
            )
        }]
    )
    tool_call = next(b for b in message.content if b.type == "tool_use")
    return tool_call.input["events"]


if __name__ == '__main__':
    from vision import extract_text

    ocr_text = extract_text(os.path.abspath('WorkDates.jpg'))
    events = parse_events(ocr_text)
    print(json.dumps(events, indent=2))