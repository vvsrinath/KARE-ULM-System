from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from student_client.api_client import ApiError, ClientApi
from student_client.branding import FULL_NAME, LOGO_PATH, SHORT_NAME
from student_client.config import (
    SERVER_ENV,
    ClientConfig,
    ConfigError,
    build_server_url,
    save_config,
    split_server_url,
)


class SetupDialog(QDialog):
    """First-run server setup. No lab IP address is hardcoded."""

    def __init__(
        self,
        config: ClientConfig,
        config_file: Path | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config
        self.config_file = config_file
        self.setWindowTitle(f"{SHORT_NAME} - Server setup")
        self.setMinimumWidth(520)

        root = QVBoxLayout(self)

        logo = QLabel()
        if LOGO_PATH.exists():
            pixmap = QPixmap(str(LOGO_PATH))
            logo.setPixmap(pixmap.scaledToWidth(220, Qt.SmoothTransformation))
        logo.setAlignment(Qt.AlignCenter)
        root.addWidget(logo)

        title = QLabel(f"<h2>{SHORT_NAME}</h2>")
        title.setAlignment(Qt.AlignCenter)
        root.addWidget(title)

        subtitle = QLabel(FULL_NAME)
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color:#475569;")
        root.addWidget(subtitle)

        form = QFormLayout()
        self.host = QLineEdit()
        self.host.setPlaceholderText("Example: lab-pc or 192.168.1.10 (no fixed default)")
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(8000)
        self.use_https = QCheckBox("Use HTTPS (only if the lab server was configured for it)")
        self.cert_path = QLineEdit()
        self.cert_path.setPlaceholderText("Optional: path to kare-ulm-server.crt from the faculty PC")
        self.cert_path.setText(self.config.server_cert_path)
        form.addRow("Lab server name or IP", self.host)
        form.addRow("Port", self.port)
        form.addRow("", self.use_https)
        form.addRow("Certificate file (HTTPS)", self.cert_path)
        root.addLayout(form)

        initial = self.config.server_url or os.environ.get(SERVER_ENV, "").strip()
        if initial:
            try:
                host, port, use_https = split_server_url(initial)
                self.host.setText(host)
                self.port.setValue(port)
                self.use_https.setChecked(use_https)
            except ConfigError:
                pass

        self.status_label = QLabel("Enter the faculty computer name or IP on your lab LAN, then test the connection.")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        buttons = QHBoxLayout()
        test_button = QPushButton("Test connection")
        test_button.clicked.connect(self.test_connection)
        save_button = QPushButton("Save and continue")
        save_button.clicked.connect(self.save_and_accept)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(test_button)
        buttons.addWidget(save_button)
        buttons.addWidget(cancel_button)
        root.addLayout(buttons)

    def server_url(self) -> str:
        return build_server_url(self.host.text(), self.port.value(), self.use_https.isChecked())

    def _set_status(self, text: str, ok: bool) -> None:
        self.status_label.setText(text)
        self.status_label.setStyleSheet("color:#15803d;" if ok else "color:#b91c1c;")

    def test_connection(self) -> bool:
        try:
            url = self.server_url()
        except ConfigError as exc:
            self._set_status(str(exc), False)
            return False

        try:
            with ClientApi(url, cert_path=self.cert_path.text().strip() or None) as api:
                health = api.health()
                client_config = api.config()
        except (ApiError, ConfigError) as exc:
            self._set_status(f"Connection failed: {exc}", False)
            return False

        lab = client_config.get("lab_id") or "-"
        self._set_status(f"Connected to {url} (status: {health.get('status')}, lab: {lab})", True)
        return True

    def save_and_accept(self) -> None:
        if not self.test_connection():
            return
        self.config.server_url = self.server_url()
        self.config.server_cert_path = self.cert_path.text().strip()
        try:
            save_config(self.config, self.config_file)
        except ConfigError as exc:
            self._set_status(f"Could not save settings: {exc}", False)
            return
        self.accept()
