"""Official zero-dependency Python client for the KenyaSMS REST API."""

from __future__ import annotations

import hashlib
import hmac
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

DEFAULT_BASE_URL = "https://kenyasms.com/api/v1"


class KenyaSmsError(Exception):
    """Raised when the KenyaSMS API returns a non-2xx or error envelope."""

    def __init__(
        self,
        message: str,
        status_code: int = 0,
        code: str = "API_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.details = details or {}


class KenyaSmsClient:
    """Thin client for https://kenyasms.com/api-documentation."""

    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        sandbox: bool = False,
        timeout: int = 30,
        transport: Optional[Callable[[str, str, Dict[str, str], Optional[bytes]], Tuple[int, str]]] = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise KenyaSmsError("KenyaSMS API key cannot be empty.", code="MISSING_API_KEY")
        self.api_key = api_key.strip()
        self.base_url = base_url.rstrip("/")
        self.sandbox = sandbox
        self.timeout = timeout
        self._transport = transport

    def send(
        self,
        sender_id: str,
        recipient: str,
        message: str,
        message_type: str = "transactional",
        idempotency_key: Optional[str] = None,
        priority: Optional[str] = None,
        schedule_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "sender_id": sender_id,
            "recipient": recipient,
            "message": message,
            "message_type": message_type,
        }
        if idempotency_key:
            payload["idempotency_key"] = idempotency_key
        if priority:
            payload["priority"] = priority
        if schedule_at:
            payload["schedule_at"] = schedule_at
        return self.request("POST", "/sms/send", payload)

    def send_bulk(
        self,
        sender_id: str,
        recipients: List[str],
        message: str,
        message_type: str = "promotional",
        schedule_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "sender_id": sender_id,
            "recipients": list(recipients),
            "message": message,
            "message_type": message_type,
        }
        if schedule_at:
            payload["schedule_at"] = schedule_at
        return self.request("POST", "/sms/bulk", payload)

    def send_personalized(
        self,
        sender_id: str,
        template: str,
        recipients: List[Dict[str, Any]],
        message_type: str = "transactional",
    ) -> Dict[str, Any]:
        return self.request(
            "POST",
            "/sms/personalized",
            {
                "sender_id": sender_id,
                "template": template,
                "message_type": message_type,
                "recipients": list(recipients),
            },
        )

    def calculate(self, message: str, message_type: str = "promotional", recipient_count: int = 1) -> Dict[str, Any]:
        return self.request(
            "POST",
            "/sms/calculate",
            {
                "message": message,
                "message_type": message_type,
                "recipient_count": recipient_count,
            },
        )

    def get_status(self, message_id: str) -> Dict[str, Any]:
        return self.request("GET", f"/sms/status/{urllib.parse.quote(message_id, safe='')}")

    def start_verification(self, phone: str, sender_id: str, **options: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"phone": phone, "sender_id": sender_id, **options}
        return self.request("POST", "/verify/start", payload)

    def check_verification(self, request_id: str, code: str) -> Dict[str, Any]:
        return self.request("POST", "/verify/check", {"request_id": request_id, "code": code})

    def lookup(self, phone: str, hlr: bool = False) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"phone": phone}
        if hlr:
            payload["hlr"] = True
        return self.request("POST", "/lookup", payload)

    @staticmethod
    def verify_webhook_signature(raw_body: bytes | str, signature_header: str, secret: str) -> bool:
        if not signature_header or not secret:
            return False
        body_bytes = raw_body.encode("utf-8") if isinstance(raw_body, str) else raw_body
        provided = signature_header[7:] if signature_header.startswith("sha256=") else signature_header
        expected = hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, provided.strip().lower())

    def request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers: Dict[str, str] = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "User-Agent": "kenyasms-python/1.0.0",
        }
        if self.sandbox:
            headers["X-Sandbox-Mode"] = "true"

        body_bytes: Optional[bytes] = None
        if payload is not None:
            body_bytes = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        if self._transport is not None:
            status_code, raw_text = self._transport(method, url, headers, body_bytes)
        else:
            req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method.upper())
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    status_code = resp.status
                    raw_text = resp.read().decode("utf-8")
            except urllib.error.HTTPError as exc:
                status_code = exc.code
                raw_text = exc.read().decode("utf-8", errors="replace")
            except urllib.error.URLError as exc:
                raise KenyaSmsError(f"Network error: {exc.reason}", code="TRANSPORT_ERROR") from exc

        try:
            decoded = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise KenyaSmsError("Invalid JSON response from KenyaSMS API.", status_code=status_code, code="INVALID_RESPONSE") from exc

        if status_code < 200 or status_code >= 300 or decoded.get("success") is False:
            err = decoded.get("error") if isinstance(decoded.get("error"), dict) else {}
            raise KenyaSmsError(
                str(err.get("message", "KenyaSMS API request failed.")),
                status_code=status_code,
                code=str(err.get("code", "API_ERROR")),
                details=err.get("details") if isinstance(err.get("details"), dict) else {},
            )

        data = decoded.get("data")
        return data if isinstance(data, dict) else decoded


__all__ = ["DEFAULT_BASE_URL", "KenyaSmsClient", "KenyaSmsError"]
