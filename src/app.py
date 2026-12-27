import json
import logging
import os
import re
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit


HOST = "0.0.0.0"
MAX_BODY_BYTES = 1024 * 1024
TOKENS = {
    "demo-admin": "admin",
    "demo-viewer": "viewer",
}
_registrations = {}
_registrations_lock = threading.Lock()
_next_id = 1


class RegistrationHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def parse_request(self):
        if not super().parse_request():
            return False
        supplied_id = self.headers.get("X-Request-Id", "").strip()
        if supplied_id and re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", supplied_id):
            self.request_id = supplied_id
        else:
            self.request_id = str(uuid.uuid4())
        return True

    def log_message(self, format_string, *args):
        logging.info(
            "X-Request-Id=%s %s",
            getattr(self, "request_id", "-"),
            format_string % args,
        )

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Request-Id", getattr(self, "request_id", "-"))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, code, message):
        self._send_json(status, {"error": {"code": code, "message": message}})

    def _role(self):
        authorization = self.headers.get("Authorization", "")
        scheme, separator, token = authorization.partition(" ")
        if not separator or scheme.lower() != "bearer" or not token:
            return None
        return TOKENS.get(token)

    def _require_role(self, allowed_roles):
        role = self._role()
        if role is None:
            self._error(401, "unauthorized", "Missing or invalid bearer token.")
            return False
        if role not in allowed_roles:
            self._error(403, "forbidden", "Insufficient permission.")
            return False
        return True

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health":
            self._send_json(200, {"status": "ok"})
            return

        if path == "/v1/registrations":
            if not self._require_role({"admin", "viewer"}):
                return
            with _registrations_lock:
                items = list(_registrations.values())
            self._send_json(200, {"registrations": items})
            return

        match = re.fullmatch(r"/v1/registrations/([^/]+)", path)
        if match:
            if not self._require_role({"admin", "viewer"}):
                return
            registration_id = unquote(match.group(1))
            with _registrations_lock:
                registration = _registrations.get(registration_id)
            if registration is None:
                self._error(404, "not_found", "Registration not found.")
                return
            self._send_json(200, {"registration": registration})
            return

        self._error(404, "not_found", "Endpoint not found.")

    def do_POST(self):
        if urlsplit(self.path).path != "/v1/registrations":
            self._error(404, "not_found", "Endpoint not found.")
            return
        if not self._require_role({"admin"}):
            return

        try:
            content_length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._error(400, "bad_request", "A valid Content-Length is required.")
            return
        if content_length < 0 or content_length > MAX_BODY_BYTES:
            self._error(400, "bad_request", "Request body size is invalid.")
            return

        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._error(400, "bad_request", "Request body must be valid JSON.")
            return
        if not isinstance(payload, dict) or set(payload) != {"eventId", "attendeeId"}:
            self._error(
                400,
                "bad_request",
                "eventId and attendeeId are required; no other fields are allowed.",
            )
            return
        if any(
            not isinstance(payload[field], str) or not payload[field].strip()
            for field in ("eventId", "attendeeId")
        ):
            self._error(
                400,
                "bad_request",
                "eventId and attendeeId must be non-empty strings.",
            )
            return

        global _next_id
        duplicate = False
        with _registrations_lock:
            duplicate = any(
                item["eventId"] == payload["eventId"]
                and item["attendeeId"] == payload["attendeeId"]
                for item in _registrations.values()
            )
            if not duplicate:
                registration = {
                    "id": str(_next_id),
                    "eventId": payload["eventId"],
                    "attendeeId": payload["attendeeId"],
                }
                _next_id += 1
                _registrations[registration["id"]] = registration

        if duplicate:
            self._error(
                409,
                "conflict",
                "This attendee is already registered for this event.",
            )
            return

        self._send_json(201, {"registration": registration})


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    port = int(os.environ.get("PORT", "8003"))
    server = ThreadingHTTPServer((HOST, port), RegistrationHandler)
    logging.info("EventHub A E3 listening on http://%s:%s", HOST, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Shutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
