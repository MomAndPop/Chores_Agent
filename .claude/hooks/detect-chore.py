#!/usr/bin/env python3
import json
import re
import sys

TRIGGER_RE = re.compile(
    r"^\s*(create chore|complete chore)\s*:?\s*(.*)$",
    re.IGNORECASE | re.DOTALL,
)


def main():
    payload = json.load(sys.stdin)
    prompt = payload.get("prompt", "")

    match = TRIGGER_RE.match(prompt)
    if not match:
        return

    trigger, text = match.group(1).lower(), match.group(2).strip()
    action = "CREATE a new chore" if trigger == "create chore" else "COMPLETE an existing chore"

    additional_context = (
        f'This message starts with the "{trigger}" trigger. '
        f"Invoke the chore-agent skill to {action}. "
        f'Raw text after the trigger: "{text}"'
    )

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": additional_context,
        }
    }))


if __name__ == "__main__":
    main()
