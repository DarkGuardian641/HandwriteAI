"""
Local lightweight development server simulating AWS Lambda Function URL.
This allows running and testing the React frontend against the exact same API contract
locally before deploying to AWS.
"""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import lambda_handler

PORT = 8000

class LocalLambdaServer(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        event = {
            "rawPath": self.path,
            "requestContext": {"http": {"method": "OPTIONS"}},
            "headers": dict(self.headers),
        }
        resp = lambda_handler.lambda_handler(event, None)
        self._send_lambda_response(resp)

    def do_GET(self):
        event = {
            "rawPath": self.path,
            "requestContext": {"http": {"method": "GET"}},
            "headers": dict(self.headers),
        }
        resp = lambda_handler.lambda_handler(event, None)
        self._send_lambda_response(resp)

    def do_POST(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        event = {
            "rawPath": self.path,
            "requestContext": {"http": {"method": "POST"}},
            "headers": dict(self.headers),
            "body": body,
        }
        resp = lambda_handler.lambda_handler(event, None)
        self._send_lambda_response(resp)

    def _send_lambda_response(self, resp):
        self.send_response(resp["statusCode"])
        headers = dict(resp.get("headers", {}))
        # Simulate AWS Lambda Function URL CORS headers locally
        headers.setdefault("Access-Control-Allow-Origin", "*")
        headers.setdefault("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        headers.setdefault("Access-Control-Allow-Headers", "Content-Type, Authorization")
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        body = resp.get("body", "")
        if body:
            self.wfile.write(body.encode("utf-8"))


def run():
    server = HTTPServer(("localhost", PORT), LocalLambdaServer)
    print(f"🚀 Local Lambda Function URL simulator running on http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")

if __name__ == "__main__":
    run()
