"""Lightweight HTTP health server for background workers deployed as Render Web Services."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
import os
import threading
from typing import Optional

logger = logging.getLogger(__name__)


def start_worker_health_server(worker_name: str) -> Optional[ThreadingHTTPServer]:
    """Bind an HTTP health endpoint on 0.0.0.0:$PORT when PORT is set in the environment.

    Render Web Services require an open port within the port-scan window even for
    queue consumers. Locally (when PORT is unset), this is a no-op.
    """
    port_raw = os.getenv("PORT", "").strip()
    if not port_raw:
        return None

    try:
        port = int(port_raw)
    except ValueError:
        logger.warning(f"Invalid PORT value '{port_raw}'; skipping worker health server.")
        return None

    payload = json.dumps({"status": "healthy", "worker": worker_name}).encode("utf-8")

    class _HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_HEAD(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()

        def log_message(self, format, *args):
            # Suppress noisy health-check access logs
            return

    server = ThreadingHTTPServer(("0.0.0.0", port), _HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info(f"Worker health server for '{worker_name}' listening on 0.0.0.0:{port}")
    return server
