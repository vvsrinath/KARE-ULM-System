import json
from urllib.parse import parse_qs

import httpx
import pytest

from student_client.api_client import ApiError, ClientApi


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/api/health":
        return httpx.Response(200, json={"status": "ok", "service": "kare-ulm-api"})
    if path == "/api/client/config":
        return httpx.Response(
            200,
            json={
                "short_name": "KARE ULM",
                "lab_id": "lab-01",
                "lab_name": "Computer Laboratory",
                "enrollment_code_required": False,
            },
        )
    if path == "/api/client/devices/enroll":
        payload = request.read()
        assert b"pc-test-device-0002" in payload
        return httpx.Response(
            200,
            json={"device_id": "pc-test-device-0002", "status": "approved", "message": "ok"},
        )
    if path == "/api/client/devices/pc-test-device-0002":
        return httpx.Response(200, json={"device_id": "pc-test-device-0002", "status": "approved"})
    if path == "/api/client/devices/pc-test-device-0002/heartbeat":
        return httpx.Response(200, json={"device_id": "pc-test-device-0002", "status": "approved"})
    if path == "/api/client/me/session":
        query = request.url.query
        if isinstance(query, bytes):
            query = query.decode()
        device_id = parse_qs(query).get("device_id", [""])[0]
        assert device_id == "pc-test-device-0002"
        return httpx.Response(
            200,
            json={
                "device_id": device_id,
                "session": {"id": 7, "title": "Lab 1", "status": "active", "exam_mode": False},
                "allocation": {"id": 3, "computer_id": 2, "computer_name": "PC-02", "status": "active"},
                "attendance": None,
            },
        )
    if path == "/api/client/attendance":
        payload = json.loads(request.read())
        assert payload == {
            "device_id": "pc-test-device-0002",
            "session_id": 7,
            "status": "present",
        }
        return httpx.Response(
            200,
            json={"id": 9, "status": "present", "message": "Attendance recorded"},
        )
    return httpx.Response(404, json={"detail": "not found"})


@pytest.fixture()
def api():
    with httpx.Client(transport=httpx.MockTransport(_handler), base_url="http://test") as http_client:
        with ClientApi("http://test", client=http_client) as client:
            yield client


def test_api_client_reads_health_and_config(api):
    assert api.health()["status"] == "ok"
    assert api.config()["lab_id"] == "lab-01"


def test_api_client_enroll_status_and_heartbeat(api):
    enrolled = api.enroll(device_id="pc-test-device-0002", device_name="Test PC")
    assert enrolled["status"] == "approved"
    assert api.device_status("pc-test-device-0002")["status"] == "approved"
    assert api.heartbeat("pc-test-device-0002")["status"] == "approved"


def test_api_client_reads_session_and_marks_attendance(api):
    session = api.me_session("pc-test-device-0002")
    assert session["session"]["id"] == 7
    assert session["allocation"]["computer_name"] == "PC-02"
    assert session["attendance"] is None

    attendance = api.mark_attendance(
        device_id="pc-test-device-0002",
        session_id=7,
        status="present",
    )
    assert attendance["status"] == "present"
    assert attendance["message"] == "Attendance recorded"


def test_api_client_reports_http_errors(tmp_path):  # noqa: ARG001
    def error_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"detail": "boom"})

    with httpx.Client(transport=httpx.MockTransport(error_handler), base_url="http://test") as http_client:
        with ClientApi("http://test", client=http_client) as client:
            with pytest.raises(ApiError, match="HTTP 500"):
                client.health()


def test_api_client_requires_server_url():
    with pytest.raises(ApiError, match="not configured"):
        ClientApi("")
