#!/usr/bin/env python3
"""Simple HTTP server with no-cache headers."""
import http.server
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def send_response_only(self, code, message=None):
        super().send_response_only(code, message)
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')

print("Serving on http://localhost:8080 (no-cache)")
http.server.HTTPServer(('', 8080), NoCacheHandler).serve_forever()
