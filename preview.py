"""Serve the site and sort dropped images with no extra setup."""

from __future__ import annotations

import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import sort_images

HOST = "127.0.0.1"
PORT = 8765


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        if self.path.split("?", 1)[0].endswith((".json", ".html")):
            self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def log_message(self, format: str, *args) -> None:
        print("%s - %s" % (self.address_string(), format % args))


def main() -> None:
    sort_images.ensure_dirs()
    sort_images.rebuild_manifest()

    watcher = threading.Thread(target=sort_images.watch, kwargs={"poll_seconds": 1.0}, daemon=True)
    watcher.start()

    handler = functools.partial(NoCacheHandler, directory=str(sort_images.ROOT))
    server = ThreadingHTTPServer((HOST, PORT), handler)
    print(f"Preview: http://{HOST}:{PORT}/", flush=True)
    print("Drop images into raw-images — they sort themselves and the page picks them up.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
