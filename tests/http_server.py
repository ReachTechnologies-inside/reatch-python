# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""A scripted HTTP server on 127.0.0.1 for the tests that need real sockets (timeouts, proxies).

Each request takes the next `Reply` of the script (a fast `200 {}` once the script is empty) and
is recorded by its request line, so the server also stands in for an HTTP proxy.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import cast


@dataclass(frozen=True)
class Reply:
    """How the server answers one request."""

    status: int = 200
    body: bytes = b"{}"
    delay: float = 0.0
    """Seconds before the status line is sent."""
    trickle: float = 0.0
    """Seconds between two body bytes; 0 sends the body at once."""


class SlowServer:
    def __init__(self) -> None:
        self.replies: list[Reply] = []
        self.request_lines: list[str] = []
        self._lock = threading.Lock()
        self._stopped = threading.Event()
        self._httpd = _Server(("127.0.0.1", 0), _Handler)
        self._httpd.owner = self
        self._thread = threading.Thread(
            target=self._httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )

    @property
    def url(self) -> str:
        host, port = self._httpd.server_address[:2]
        return f"http://{host!s}:{port}"

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stopped.set()  # ends the pauses of handlers still answering
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join()

    def next_reply(self, request_line: str) -> Reply:
        with self._lock:
            self.request_lines.append(request_line)
            return self.replies.pop(0) if self.replies else Reply()

    def pause(self, seconds: float) -> None:
        self._stopped.wait(seconds)


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    owner: SlowServer

    def handle_error(self, request: object, client_address: object) -> None:
        """A client that gave up (timeout) is expected: no traceback on stderr."""


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self._answer()

    def do_POST(self) -> None:
        self._answer()

    def do_PATCH(self) -> None:
        self._answer()

    def do_DELETE(self) -> None:
        self._answer()

    def log_message(self, format: str, *args: object) -> None:
        """Silent."""

    def _answer(self) -> None:
        owner = cast(_Server, self.server).owner
        reply = owner.next_reply(self.requestline)
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        owner.pause(reply.delay)
        try:
            self.send_response(reply.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply.body)))
            self.end_headers()
            if reply.trickle <= 0:
                self.wfile.write(reply.body)
                return
            for index in range(len(reply.body)):
                self.wfile.write(reply.body[index : index + 1])
                self.wfile.flush()
                owner.pause(reply.trickle)
        except OSError:
            pass  # the client closed the connection
