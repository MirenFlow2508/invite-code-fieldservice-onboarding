"""Invite-gated onboarding for a small field-service community."""
from dataclasses import asdict, dataclass
import json
import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class OnboardingRequest:
    invite_code: str
    email: str
    password: str
    name: str
    technician_id: str


@dataclass
class WorkOrderUpdate:
    work_order_id: str
    dispatch_status: str
    photo_urls: list[str]
    follow_up_note: str


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(code)
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, opener: Callable[..., Any] = urlopen):
        self.key = os.environ["INFRAI_API_KEY"]
        self.opener = opener

    def post(self, path: str, body: dict[str, Any], attempts: int = 3) -> dict[str, Any]:
        request = Request(
            "https://api.infrai.cc" + path,
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(attempts):
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError:
                if attempt + 1 == attempts:
                    raise
                time.sleep(2**attempt)
                continue
            if not envelope.get("ok"):
                if status == 429 and attempt + 1 < attempts:
                    time.sleep(2**attempt)
                    continue
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope.get("data", {})
        raise RuntimeError("request did not complete")


def onboard(request: OnboardingRequest, client: InfraiClient) -> dict[str, Any]:
    if request.invite_code != os.environ.get("FIELD_SERVICE_INVITE_CODE", "field-2026"):
        return {"accepted": False, "reason": "invite_code_required"}
    user = client.post("/v1/auth/user/create", {
        "email": request.email, "password": request.password, "name": request.name,
        "metadata": {"technician_id": request.technician_id}, "vendor": "in-house",
        "mode": "default_vendor", "idempotency_key": "technician-" + request.technician_id,
    })
    session = client.post("/v1/auth/session/create", {
        "user_id": user["user_id"], "method": "password", "mfa_factor": None, "require_mfa": False,
    })
    return {"accepted": True, "user": user, "session": session}


class ServiceHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != "/onboarding":
            self.send_error(404)
            return
        size = int(self.headers.get("Content-Length", "0"))
        payload = OnboardingRequest(**json.loads(self.rfile.read(size)))
        try:
            result = onboard(payload, InfraiClient())
            status = 201 if result["accepted"] else 403
        except InfraiError as error:
            result, status = {"accepted": False, "error": error.detail}, error.status
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode("utf-8"))


def run() -> None:
    HTTPServer(("127.0.0.1", 8080), ServiceHandler).serve_forever()


if __name__ == "__main__":
    run()
