#!/usr/bin/env python3
"""
Simple HTTP server for the J.Crew Monkey Edition site.
"""

import http.server
import socketserver
import os
from pathlib import Path

PORT = 8000

# Change to site directory
site_dir = Path(__file__).parent / "site"
os.chdir(site_dir)

Handler = http.server.SimpleHTTPRequestHandler

print("\n" + "="*60)
print("🐵 Monkey J.Crew running at http://localhost:8000")
print("   Homepage: http://localhost:8000/")
print("="*60)
print("\nPress Ctrl+C to stop the server\n")

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🐵 Server stopped. Thanks for visiting Monkey J.Crew!\n")
