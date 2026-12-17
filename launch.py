"""Zero-install local demo for macOS. No model or third-party imports required."""
import argparse
import json
import mimetypes
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from service import HEADERS, STATIC, WEB, get_json


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        port = self.server.server_port
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            return self.send_error(400)
        path = urlsplit(self.path).path
        if path in STATIC:
            data = (WEB / STATIC[path]).read_bytes()
            content_type = mimetypes.guess_type(STATIC[path])[0]
        else:
            try:
                data = json.dumps(get_json(path)).encode()
            except KeyError:
                return self.send_error(404)
            content_type = "application/json"
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for key, value in HEADERS.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    with server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"CP2000 Lab is running offline at {url}\nPress Control+C to stop.", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
