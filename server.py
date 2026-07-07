Wimport json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PORT = int(os.getenv("PORT", "8080"))
HTML_PATH = os.path.join(os.path.dirname(__file__), "monetag_app.html")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/monetag" or parsed.path == "/":
            self.serve_html()
        elif parsed.path == "/webhook":
            self.send_json({"ok": True, "message": "Use POST for webhook"})
        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/webhook":
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len)
            try:
                data = json.loads(body)
                logger.info(f"Webhook received: {data}")
                self.send_json({"ok": True})
            except Exception as e:
                logger.error(f"Webhook error: {e}")
                self.send_json({"ok": False, "error": str(e)}, 400)
        else:
            self.send_error(404)

    def serve_html(self):
        try:
            with open(HTML_PATH, "rb") as f:
                html = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
        except FileNotFoundError:
            self.send_error(500, "HTML file not found")

    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, format, *args):
        logger.info(f"{self.client_address[0]} - {format % args}")

def main():
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    logger.info(f"Server running on port {PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()

if __name__ == "__main__":
    main()

__ANYCLA_SHIZUKU_EXIT_29879055999590__0
