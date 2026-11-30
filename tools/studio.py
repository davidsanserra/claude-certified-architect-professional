"""Open the CCAR-P Study Studio locally.

    python tools/studio.py            # build data, serve on http://localhost:8765, open the browser
    python tools/studio.py --no-open  # same, without opening a browser (used by .claude/launch.json)
    python tools/studio.py --port 9000

The Studio is a static page (studio/index.html). This script runs build_studio.py
first, so the page picks up your exam date and hours (my/profile.json) and every
answer you gave in Claude Code or the CLI (progress/progress.json). Progress made in
the Studio itself is kept in your browser's local storage.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description="Build and serve the Study Studio.")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true", help="don't open a browser")
    a = ap.parse_args()

    r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_studio.py")])
    if r.returncode:
        return r.returncode

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "studio"))
    handler.log_message = lambda *args: None  # keep the terminal quiet
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.TCPServer(("127.0.0.1", a.port), handler)
    except OSError:
        print(f"Port {a.port} is busy. Is the Studio already open? Try --port {a.port + 1}.")
        return 1
    url = f"http://localhost:{a.port}/"
    print(f"Study Studio: {url}   (Ctrl+C to stop)", flush=True)
    if not a.no_open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
