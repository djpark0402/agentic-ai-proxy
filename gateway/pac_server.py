from __future__ import annotations

import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAC_PATH = Path(__file__).parent / "proxy.pac"
PORT = int(os.getenv("PAC_PORT", "8889"))
PROXY_ENDPOINT = os.getenv("PROXY_ENDPOINT", "127.0.0.1:8888")
PLACEHOLDER = b"__PROXY_ENDPOINT__"


class PACHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path not in ("/proxy.pac", "/wpad.dat"):
            self.send_error(404)
            return
        body = PAC_PATH.read_bytes().replace(
            PLACEHOLDER, PROXY_ENDPOINT.encode("utf-8")
        )
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ns-proxy-autoconfig")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: object) -> None:
        print("[pac-server] " + fmt % args)


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), PACHandler)
    print(f"[pac-server] serving {PAC_PATH.name} at http://0.0.0.0:{PORT}/proxy.pac")
    print(f"[pac-server] PROXY_ENDPOINT = {PROXY_ENDPOINT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
