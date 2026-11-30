"""PostToolUse hook (matcher: Edit|Write): formats the file that was just edited.

PostToolUse runs AFTER the tool: it cannot undo it. Here it only improves the result
(formatting) and never blocks: if the formatter is not installed, it reports on stderr and exits with 0.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

FORMATTERS = {
    ".py": (["ruff", "format"], "ruff"),
    ".js": (["npx", "--no-install", "prettier", "--write"], "npx"),
    ".ts": (["npx", "--no-install", "prettier", "--write"], "npx"),
    ".tsx": (["npx", "--no-install", "prettier", "--write"], "npx"),
    ".json": (["npx", "--no-install", "prettier", "--write"], "npx"),
}


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    file_path = (payload.get("tool_input") or {}).get("file_path")
    if not file_path:
        return 0

    suffix = Path(file_path).suffix.lower()
    if suffix not in FORMATTERS:
        return 0
    cmd, binary = FORMATTERS[suffix]
    if shutil.which(binary) is None:
        print(f"format_file: '{binary}' is not installed; skipping formatting of {file_path}", file=sys.stderr)
        return 0

    result = subprocess.run([*cmd, file_path], capture_output=True, text=True, timeout=50)
    if result.returncode != 0:
        print(f"format_file: the formatter failed on {file_path}: {result.stderr[:300]}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
