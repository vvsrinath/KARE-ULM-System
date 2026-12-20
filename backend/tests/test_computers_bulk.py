"""Manual computer entry by IP/MAC + bulk sheet import (Admin portal)."""

import io
import uuid

from openpyxl import Workbook, load_workbook

from app.database.session import SessionLocal
from app.models.operations import Computer
from app.services.computer_service import normalize_mac, validate_ip


def test_mac_and_ip_normalization():
    assert normalize_mac("aa:bb:cc:dd:ee:ff") == "AA:BB:CC:DD:EE:FF"
    assert normalize_mac("AA-BB-CC-DD-EE-FF") == "AA:BB:CC:DD:EE:FF"
    assert normalize_mac("aabbccddeeff") == "AA:BB:CC:DD:EE:FF"
    assert normalize_mac("") is None
    assert normalize_mac(None) is None
    try:
        normalize_mac("not-a-mac")
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    assert validate_ip("192.168.1.21") == "192.168.1.21"
    try:
        validate_ip("999.1.1.1")
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


def test_create_computer_with_mac_and_duplicate_mac_rejected(api_client, admin_headers):
    tag = uuid.uuid4().hex[:6].upper()
    mac = f"AA:BB:CC:DD:{tag[:2]}:{tag[-2:]}"
    created = api_client.post(
        "/api/operations/computers",
        headers=admin_headers,
        json={"name": f"MACPC-{tag}", "mac_address": mac.lower().replace(":", "-"), "ip_address": "192.168.1.50", "status": "available"},
    )
    assert created.status_code == 201, created.text
    assert created.json()["mac_address"] == mac

    duplicate = api_client.post(
        "/api/operations/computers",
        headers=admin_headers,
        json={"name": f"MACPC2-{tag}", "mac_address": mac, "ip_address": "192.168.1.51"},
    )
    assert duplicate.status_code == 409

    bad_mac = api_client.post(
        "/api/operations/computers",
        headers=admin_headers,
        json={"name": f"MACPC3-{tag}", "mac_address": "ZZ:ZZ:ZZ:ZZ:ZZ:ZZ"},
    )
    assert bad_mac.status_code == 422

    bad_ip = api_client.post(
        "/api/operations/computers",
        headers=admin_headers,
        json={"name": f"MACPC4-{tag}", "ip_address": "999.999.0.1"},
    )
    assert bad_ip.status_code == 422


def _computers_workbook(rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Computers"
    ws.append(["name", "mac_address", "ip_address", "hostname", "status", "lab_id", "specs"])
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_bulk_computer_import_create_update_and_errors(api_client, admin_headers):
    tag = uuid.uuid4().hex[:5].upper()
    mac1 = f"AA:BB:CC:11:{tag[:2]}:01"
    content = _computers_workbook([
        [f"BULKPC-{tag}-1", mac1, "192.168.1.61", f"host-{tag}-1", "available", "lab-01", ""],
        [f"BULKPC-{tag}-2", "", "192.168.1.62", None, "offline", "lab-01", ""],
        [f"BULKPC-{tag}-BAD", "not-a-mac", "192.168.1.63", None, "available", "lab-01", ""],
        [f"BULKPC-{tag}-BADIP", "", "999.0.0.1", None, "available", "lab-01", ""],
    ])
    res = api_client.post(
        "/api/v1/admin/sheets/computers",
        headers=admin_headers,
        files={"file": ("computers.xlsx", io.BytesIO(content), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["created"] == 2
    assert len(body["errors"]) == 2

    # Re-upload with changed IP for the MAC row: updates, does not duplicate.
    content2 = _computers_workbook([
        [f"BULKPC-{tag}-1", mac1.lower(), "192.168.1.99", f"host-{tag}-1", "available", "lab-01", ""],
    ])
    res2 = api_client.post(
        "/api/v1/admin/sheets/computers",
        headers=admin_headers,
        files={"file": ("computers.xlsx", io.BytesIO(content2), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert res2.status_code == 200, res2.text
    assert res2.json()["created"] == 0
    assert res2.json()["updated"] == 1

    with SessionLocal() as db:
        row = db.query(Computer).filter(Computer.mac_address == mac1).first()
        assert row is not None and row.ip_address == "192.168.1.99"
        assert db.query(Computer).filter(Computer.name == f"BULKPC-{tag}-1").count() == 1


def test_computers_template_and_combined_upload(api_client, admin_headers):
    tpl = api_client.get("/api/v1/admin/sheets/computers-template.xlsx", headers=admin_headers)
    assert tpl.status_code == 200
    wb = load_workbook(io.BytesIO(tpl.content), read_only=True)
    assert wb.sheetnames == ["Computers"]
    headers = [c.value for c in next(wb["Computers"].iter_rows(min_row=1, max_row=1))]
    assert headers == ["name", "mac_address", "ip_address", "hostname", "status", "lab_id", "specs"]
    wb.close()

    assert api_client.get("/api/v1/admin/sheets/computers-template.xlsx").status_code == 401

    # Combined workbook with a Computers sheet routes to the importer.
    tag = uuid.uuid4().hex[:5].upper()
    wb = Workbook()
    ws = wb.active
    ws.title = "Computers"
    ws.append(["name", "mac_address", "ip_address", "hostname", "status", "lab_id", "specs"])
    ws.append([f"COMBPC-{tag}", f"AA:BB:CC:22:{tag[:2]}:02", "192.168.1.70", None, "available", "lab-01", ""])
    buf = io.BytesIO(); wb.save(buf)
    res = api_client.post(
        "/api/v1/admin/sheets/upload",
        headers=admin_headers,
        files={"file": ("combined.xlsx", io.BytesIO(buf.getvalue()), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"deactivate_missing": "false"},
    )
    assert res.status_code == 200, res.text
    assert res.json()["computers"]["created"] == 1
