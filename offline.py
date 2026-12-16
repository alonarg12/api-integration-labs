"""Loopback-only practice server. Run with Python 3.12."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from orders import Orders


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health":
            return self.reply(200, {"status": "ok"})
        if path.startswith("/v1/orders/"):
            return self.reply(*self.server.store.get(path[11:]))
        self.reply(404, {"error": "not_found"})

    def do_POST(self):
        if urlsplit(self.path).path != "/v1/orders":
            return self.reply(404, {"error": "not_found"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
        except ValueError:
            return self.reply(422, {"error": "invalid_body"})
        self.reply(*self.server.store.create(payload, self.headers.get("Idempotency-Key")))


def server(port):
    instance = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    instance.store = Orders()
    return instance


if __name__ == "__main__":
    with server(8010) as http:
        print("Offline lab at http://127.0.0.1:8010/health · Ctrl+C to stop")
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
