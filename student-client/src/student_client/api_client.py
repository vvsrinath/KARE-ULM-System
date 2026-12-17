from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from student_client import __version__
from student_client.config import normalize_server_url


class ApiError(Exception):
    """User-friendly error raised for any backend communication failure."""


class ClientApi:
    def __init__(
        self,
        server_url: str,
        *,
        timeout: float = 5.0,
        client: httpx.Client | None = None,
        cert_path: str | None = None,
    ) -> None:
        self.base_url = normalize_server_url(server_url)
        if not self.base_url:
            raise ApiError("The lab server address is not configured")
        self.cert_path = (cert_path or "").strip() or None
        verify: bool | str = self.cert_path if self.cert_path else True
        self._client = client or httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            verify=verify,
            headers={"User-Agent": f"KARE-ULM-Student/{__version__}"},
        )
        self._owns_client = client is None

    def __enter__(self) -> ClientApi:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _request(self, method: str, path: str, *, token: str | None = None, **kwargs: Any) -> dict[str, Any]:
        headers = dict(kwargs.pop("headers", {}) or {})
        if token:
            headers["Authorization"] = f"Bearer {token}"
        kwargs["headers"] = headers
        try:
            response = self._client.request(method, path, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(f"Cannot reach {self.base_url} ({exc.__class__.__name__})") from exc

        if response.status_code >= 400:
            detail = ""
            try:
                payload = response.json()
                if isinstance(payload, dict):
                    detail = str(payload.get("detail") or payload.get("message") or "")
            except ValueError:
                detail = response.text.strip()
            suffix = f": {detail}" if detail else ""
            raise ApiError(f"Server returned HTTP {response.status_code}{suffix}")

        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError("The lab server returned an invalid response") from exc
        if not isinstance(payload, dict):
            raise ApiError("The lab server returned an unexpected response")
        return payload

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/health")

    def config(self) -> dict[str, Any]:
        return self._request("GET", "/api/client/config")

    def semester_status(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/semester/status")

    def student_login(self, *, register_no: str, password: str, device_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/student-auth/login",
            json={"register_no": register_no, "password": password, "device_id": device_id},
        )

    def student_change_password(self, *, token: str, current_password: str, new_password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/student-auth/change-password",
            token=token,
            json={"current_password": current_password, "new_password": new_password},
        )

    def enroll(
        self,
        *,
        device_id: str,
        device_name: str,
        os_info: str | None = None,
        app_version: str = __version__,
        enrollment_code: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/client/devices/enroll",
            json={
                "device_id": device_id,
                "device_name": device_name,
                "os_info": os_info,
                "app_version": app_version,
                "enrollment_code": enrollment_code,
            },
        )

    def device_status(self, device_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/client/devices/{device_id}")

    def heartbeat(self, device_id: str) -> dict[str, Any]:
        return self._request("POST", f"/api/client/devices/{device_id}/heartbeat")

    def current_exam(self, device_id: str, *, token: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/api/client/me/exam?device_id={quote(device_id)}", token=token)

    def mark_exam_attendance(
        self,
        *,
        device_id: str,
        exam_session_id: int,
        status: str = "present",
        token: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/client/exams/attendance",
            token=token,
            json={"device_id": device_id, "exam_session_id": exam_session_id, "status": status},
        )

    def me_session(self, device_id: str, *, token: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/api/client/me/session?device_id={quote(device_id)}", token=token)

    def mark_attendance(
        self,
        *,
        device_id: str,
        session_id: int,
        status: str = "present",
        token: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/client/attendance",
            token=token,
            json={"device_id": device_id, "session_id": session_id, "status": status},
        )
