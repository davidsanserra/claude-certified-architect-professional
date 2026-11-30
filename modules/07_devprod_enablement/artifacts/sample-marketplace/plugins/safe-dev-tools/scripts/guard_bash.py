"""PreToolUse hook (matcher: Bash): deterministically blocks dangerous commands.

Contract (code.claude.com/docs/en/hooks):
- Receives on stdin a JSON object with tool_name, tool_input (tool_input.command for Bash), session_id, cwd...
- exit 0  -> no decision: the normal permission flow continues.
- exit 2  -> BLOCKS; stderr is the reason Claude sees.
- exit 1  -> NON-blocking error (the action proceeds). Never use 1 to enforce a policy.

Uses only the standard library so it doesn't depend on the developer's environment.
"""
from __future__ import annotations

import json
import re
import sys

BLOCK_RULES: list[tuple[str, str]] = [
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+(/|~|\*|\.\s*$)", "recursive deletion of a root/broad path"),
    (r"\bgit\s+push\b.*(--force\b|\s-f\b|--force-with-lease\b)", "forced git push"),
    (r"\bgit\s+push\b.*\b(main|master|release/\S+)\b", "direct push to a protected branch; open a PR"),
    (r"--no-verify\b", "skipping git hooks"),
    (r"\b(curl|wget)\b[^|]*\|\s*(sh|bash|zsh|python3?)\b", "executing downloaded code without review"),
    (r"(^|[\s;&|])(cat|less|more|head|tail|type)\s+[^|;&]*\.env\b", "reading .env files that contain secrets"),
    (r"\bchmod\s+(-R\s+)?777\b", "777 permissions"),
]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("guard_bash: input is not JSON; passing through to the normal permission flow", file=sys.stderr)
        return 0  # no decision; deny rules and the permission mode still apply

    if payload.get("tool_name") != "Bash":
        return 0
    command = (payload.get("tool_input") or {}).get("command", "")

    for pattern, reason in BLOCK_RULES:
        if re.search(pattern, command):
            print(f"Blocked by safe-dev-tools: {reason}. Command: {command!r}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
