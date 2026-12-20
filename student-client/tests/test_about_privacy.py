"""About / Privacy Policy / Contact dialogs in the student client."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402

from student_client.branding import COPYRIGHT_YEAR, OWNER, SHORT_NAME  # noqa: E402
from student_client.config import ClientConfig, save_config  # noqa: E402
from student_client.ui.main_window import (  # noqa: E402
    MainWindow,
    build_about_html,
    build_contact_html,
    build_privacy_html,
)


def _flat(html: str) -> str:
    return " ".join(html.split())


def test_about_html_has_copyright_ownership_only_here():
    html = _flat(build_about_html())
    assert f"Copyright © {COPYRIGHT_YEAR} {OWNER}. All rights reserved." in html
    assert "owned exclusively by" in html
    assert SHORT_NAME in html


def test_privacy_html_covers_collection_and_lan_only():
    html = build_privacy_html()
    assert "Privacy Policy" in html
    assert "no internet" in html.lower()
    assert "Main Faculty PC" in html
    assert "registration number" in html.lower()
    assert "hash" in html.lower()
    assert OWNER in html


def test_contact_html_names_support_without_invented_details():
    html = _flat(build_contact_html())
    assert OWNER in html
    assert "supplied with your laboratory installation" in html


def test_window_has_about_privacy_contact_buttons(tmp_path):
    config_path = tmp_path / "config.json"
    save_config(ClientConfig(server_url="http://127.0.0.1:8000", device_id="test-device-12345"), config_path)
    app = QApplication.instance() or QApplication([])
    window = MainWindow(config_path, open_setup_on_start=False, refresh_on_start=False)
    window.timer.stop()
    texts = [b.text() for b in window.findChildren(QPushButton)]
    assert "About" in texts
    assert "Privacy Policy" in texts
    assert "Contact" in texts
    window.close()
