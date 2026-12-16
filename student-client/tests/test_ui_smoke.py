import pytest

from student_client.config import ClientConfig, save_config

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from student_client.ui.main_window import MainWindow  # noqa: E402


def test_main_window_builds_without_network(tmp_path):
    config_file = tmp_path / "student-client.json"
    save_config(
        ClientConfig(
            server_url="http://127.0.0.1:8000",
            device_id="pc-smoke-device-0001",
            device_name="Smoke Test PC",
        ),
        config_file,
    )

    app = QApplication.instance() or QApplication([])
    window = MainWindow(config_file, open_setup_on_start=False, refresh_on_start=False)
    window.timer.stop()
    window.show()
    app.processEvents()

    assert "KARE ULM" in window.windowTitle()
    assert "pc-smoke-device-0001" in window.device_label.text()
    window.close()


def test_main_window_renders_real_session_payload(tmp_path):
    config_file = tmp_path / "student-client.json"
    save_config(ClientConfig(server_url="http://127.0.0.1:8000"), config_file)

    app = QApplication.instance() or QApplication([])
    window = MainWindow(config_file, open_setup_on_start=False, refresh_on_start=False)
    window.timer.stop()

    window._render_session(
        {
            "session": {"id": 7, "title": "Lab 1", "status": "active", "exam_mode": False},
            "allocation": {"computer_name": "PC-02"},
            "attendance": None,
        }
    )

    assert window.current_session_id == 7
    assert "Lab 1" in window.session_label.text()
    assert window.allocation_label.text() == "PC-02"
    assert window.attendance_label.text() == "Not marked"
    assert window.attendance_button.isEnabled()
    window.close()
