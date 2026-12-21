#!/usr/bin/env python3
"""
Demo static server — boots the frontend templates without the Django backend.

Usage (from src/frontend/):
    python3 demo/serve.py            # serves on http://127.0.0.1:8001
    python3 demo/serve.py 9000       # custom port

Then open:
    http://127.0.0.1:8001/register.html          -> production wiring
    http://127.0.0.1:8001/register.html?demo     -> mock API (no backend)
"""

import http.server
import os
import socketserver
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        # Keep the output tidy: still log a single line per request.
        print(f"[demo] {self.address_string()} - {format % args}")


with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
    print(f"Serving {ROOT}")
    print(f"  http://127.0.0.1:{PORT}/register.html          -> production wiring")
    print(f"  http://127.0.0.1:{PORT}/register.html?demo     -> mock API (no backend)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
