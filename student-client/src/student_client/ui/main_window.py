from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pathlib import Path

try:
    IST = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:  # Windows without the tzdata package
    IST = timezone(timedelta(hours=5, minutes=30), "IST")

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from student_client import __version__
from student_client.api_client import ApiError, ClientApi
from student_client.branding import (
    COPYRIGHT_YEAR,
    CREATOR,
    DEVELOPER,
    EMAIL,
    FOOTER_NAME,
    FORMER_INSTITUTION_NAME,
    FULL_NAME,
    INSTITUTION_NAME,
    KLU_EMAIL,
    LINKEDIN_URL,
    LOGO_PATH,
    OWNER,
    PORTFOLIO_URL,
    SHORT_NAME,
    SYSTEM_NAME,
    window_title,
)
from student_client.config import (
    ClientConfig,
    ConfigError,
    config_path,
    load_config,
    save_config,
)
from student_client.device_identity import os_info
from student_client.ui.setup_dialog import SetupDialog


def build_about_html() -> str:
    return f"""
    <h3 style="margin-top:0;">About {SHORT_NAME}</h3>
    <p><b>{SHORT_NAME}</b> — University Lab Monitoring and Management System (student client)<br>
    Version {__version__}</p>
    <p>{FULL_NAME}</p>
    <p>Offline, LAN-only laboratory client. It connects only to your Main Faculty PC
    on the lab network — no internet or cloud service is used.</p>
    <p>This app is used during your lab practicals and examinations: sign in with your
    registration number, see your allocated PC and seat, and mark your attendance.
    Faculty control the sessions and exams from the Main Faculty PC; this app simply
    connects to it and shows what faculty have set for you.</p>
    <hr>
    <p><b>Copyright \u00a9 {COPYRIGHT_YEAR} {OWNER}. All rights reserved.</b></p>
    <p>KARE ULM software, source code, interface design and documentation are owned
    exclusively by {OWNER}.</p>
    <p>Developed by <b>{DEVELOPER}</b><br>Created by <b>{CREATOR}</b></p>
    <p>
      <a href="mailto:{EMAIL}">{EMAIL}</a><br>
      <a href="mailto:{KLU_EMAIL}">{KLU_EMAIL}</a><br>
      <a href="{LINKEDIN_URL}">LinkedIn</a><br>
      <a href="{PORTFOLIO_URL}">Portfolio</a>
    </p>
    """


def build_privacy_html() -> str:
    return f"""
    <h3 style="margin-top:0;">Privacy Policy — {SHORT_NAME} Student Client</h3>
    <p>Last updated: December 2026. This policy explains, in plain language, what this
    app collects and where it goes. The app is built for a closed laboratory LAN:
    <b>there is no internet connection, no cloud service, no advertising and no
    tracking/analytics in this software.</b></p>
    <h4>1. What this app collects</h4>
    <ul>
      <li><b>This PC's identity:</b> a random device ID created on first run, plus the
      computer name, operating-system info and app version shown during enrolment.</li>
      <li><b>Connection heartbeats:</b> the time this PC last checked in, so faculty can
      see which lab PCs are online.</li>
      <li><b>Your sign-in:</b> your registration number and password, sent only to the
      Main Faculty PC to sign you in. The faculty server stores your password as a
      one-way hash; this app never stores your password in readable form.</li>
      <li><b>Lab activity you create:</b> the practical sessions, allocated PC,
      attendance and examination attendance you mark, with date/time (IST).</li>
    </ul>
    <h4>2. Where the data goes</h4>
    <p>Only to the <b>Main Faculty PC server on your laboratory LAN</b> (the address in
    <i>Change server</i> settings) and stored in that PC's local database. Nothing is
    sent to the internet, to KARE central systems, or to any third party, and nothing
    is sold or shared for advertising.</p>
    <h4>3. What stays on this PC</h4>
    <p>A small settings file in your user profile (server address, device ID, your
    signed-in session token and registration number) so the app can reconnect
    automatically. No location, browsing, contacts, files or camera/microphone data
    is accessed or collected by this app.</p>
    <h4>4. What faculty can see</h4>
    <p>Faculty and the administrator can see device enrolment/approval status, online
    times, your sign-in registration number, class enrolments, and your recorded
    attendance/examination attendance. At semester end these records are archived
    on the faculty PC (they are not published online).</p>
    <h4>5. Your choices</h4>
    <p>Use this app only on lab PCs for lab work. Ask your faculty to deactivate or
    remove this PC's enrolment if you leave the lab. Questions about this policy or
    your records: see <b>Contact</b> in this app.</p>
    <hr>
    <p>Software owner and support contact: <b>{OWNER}</b>.</p>
    """


def build_contact_html() -> str:
    return f"""
    <h3 style="margin-top:0;">Contact — {SHORT_NAME} Support</h3>
    <p><b>{OWNER}</b></p>
    <p>KARE ULM product support: updates, maintenance, semester renewal and
    licence questions for your laboratory.</p>
    <p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a><br>
    University email: <a href="mailto:{KLU_EMAIL}">{KLU_EMAIL}</a><br>
    LinkedIn: <a href="{LINKEDIN_URL}">{LINKEDIN_URL}</a><br>
    Portfolio: <a href="{PORTFOLIO_URL}">{PORTFOLIO_URL}</a></p>
    <p>Developed and created by {DEVELOPER}.</p>
    <p>For day-to-day lab help (sign-in, attendance, PC faults), please ask your
    lab faculty first — they can see this PC's connection status on the dashboard.</p>
    """


class MainWindow(QMainWindow):
    def __init__(
        self,
        config_file: Path | None = None,
        *,
        open_setup_on_start: bool = True,
        refresh_on_start: bool = True,
    ) -> None:
        super().__init__()
        self.config_file = config_file
        self.config: ClientConfig = load_config(config_file)
        self.enrollment_status = "unknown"
        self.current_session_id: int | None = None
        self.current_exam_id: int | None = None
        self.semester_locked = False

        self.setMinimumWidth(720)
        self.setWindowTitle(window_title(self.config.lab_id or None))
        self._build_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_status)
        self.timer.start(max(5, self.config.poll_interval_seconds) * 1000)

        if self.config.is_configured:
            if refresh_on_start:
                QTimer.singleShot(0, self.refresh_status)
        elif open_setup_on_start:
            QTimer.singleShot(0, self.open_setup)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        brand_row = QHBoxLayout()
        logo = QLabel()
        if LOGO_PATH.exists():
            pixmap = QPixmap(str(LOGO_PATH))
            logo.setPixmap(pixmap.scaled(200, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        brand_row.addWidget(logo)

        brand_text = QVBoxLayout()
        short = QLabel(f"<h2 style='margin:0;'>{SHORT_NAME}</h2>")
        institution = QLabel(INSTITUTION_NAME)
        former = QLabel(FORMER_INSTITUTION_NAME)
        system = QLabel(SYSTEM_NAME)
        for label in (institution, former, system):
            label.setStyleSheet("color:#475569;")
            label.setWordWrap(True)
        brand_text.addWidget(short)
        brand_text.addWidget(institution)
        brand_text.addWidget(former)
        brand_text.addWidget(system)
        brand_row.addLayout(brand_text, 1)
        root.addLayout(brand_row)

        status_group = QGroupBox("Local lab connection")
        form = QFormLayout(status_group)
        self.connection_label = QLabel("Not checked")
        self.server_label = QLabel(self.config.server_url or "Not configured")
        self.lab_label = QLabel(self.config.lab_id or "-")
        self.device_label = QLabel(self.config.device_id)
        self.device_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.enrollment_label = QLabel("Unknown")
        self.session_label = QLabel("No active session")
        self.allocation_label = QLabel("-")
        self.attendance_label = QLabel("-")
        self.exam_label = QLabel("No active examination")
        form.addRow("Connection", self.connection_label)
        form.addRow("Server", self.server_label)
        form.addRow("Lab", self.lab_label)
        form.addRow("This PC", self.device_label)
        form.addRow("Enrollment", self.enrollment_label)
        form.addRow("Session", self.session_label)
        form.addRow("Allocated PC", self.allocation_label)
        form.addRow("Attendance", self.attendance_label)
        form.addRow("Examination", self.exam_label)
        root.addWidget(status_group)

        enroll_group = QGroupBox("Enroll this PC")
        enroll_row = QHBoxLayout(enroll_group)
        self.code_edit = QLineEdit()
        self.code_edit.setPlaceholderText("Enrollment code (leave blank if your lab does not use one)")
        self.code_edit.setEchoMode(QLineEdit.Password)
        self.enroll_button = QPushButton("Enroll / refresh")
        self.enroll_button.clicked.connect(self.enroll)
        self.attendance_button = QPushButton("Mark attendance")
        self.attendance_button.clicked.connect(self.mark_attendance)
        self.attendance_button.setEnabled(False)
        self.exam_attendance_button = QPushButton("Mark exam attendance")
        self.exam_attendance_button.clicked.connect(self.mark_exam_attendance)
        self.exam_attendance_button.setEnabled(False)
        enroll_row.addWidget(self.code_edit, 1)
        enroll_row.addWidget(self.enroll_button)
        enroll_row.addWidget(self.attendance_button)
        enroll_row.addWidget(self.exam_attendance_button)
        root.addWidget(enroll_group)

        student_group = QGroupBox("Student sign-in")
        student_form = QFormLayout(student_group)
        self.student_register_edit = QLineEdit()
        self.student_register_edit.setPlaceholderText("Registration number")
        self.student_register_edit.setText(self.config.student_register_no)
        self.student_password_edit = QLineEdit()
        self.student_password_edit.setPlaceholderText("Password")
        self.student_password_edit.setEchoMode(QLineEdit.Password)
        self.password_toggle_button = QPushButton("Show")
        self.password_toggle_button.setMaximumWidth(64)
        self.password_toggle_button.clicked.connect(self._toggle_password_visibility)
        password_row = QHBoxLayout()
        password_row.addWidget(self.student_password_edit, 1)
        password_row.addWidget(self.password_toggle_button)
        self.student_label = QLabel("Not signed in")
        self.student_login_button = QPushButton("Sign in as student")
        self.student_login_button.clicked.connect(self.student_sign_in)
        student_form.addRow("Registration No", self.student_register_edit)
        student_form.addRow("Password", password_row)
        student_form.addRow("", self.student_login_button)
        student_form.addRow("Student", self.student_label)
        root.addWidget(student_group)

        actions = QHBoxLayout()
        refresh_button = QPushButton("Refresh status")
        refresh_button.clicked.connect(self.refresh_status)
        setup_button = QPushButton("Change server")
        setup_button.clicked.connect(self.open_setup)
        folder_button = QPushButton("Open config folder")
        folder_button.clicked.connect(self.open_config_folder)
        about_button = QPushButton("About")
        about_button.clicked.connect(self._show_about)
        privacy_button = QPushButton("Privacy Policy")
        privacy_button.clicked.connect(self._show_privacy)
        contact_button = QPushButton("Contact")
        contact_button.clicked.connect(self._show_contact)
        actions.addWidget(refresh_button)
        actions.addWidget(setup_button)
        actions.addWidget(folder_button)
        actions.addWidget(about_button)
        actions.addWidget(privacy_button)
        actions.addWidget(contact_button)
        actions.addStretch(1)
        root.addLayout(actions)

        note = QLabel(
            "This client verifies the local lab server, enrolls this PC, shows the current session "
            "and allocated PC, and can mark attendance when faculty have an active session. "
            "During examinations it shows your exam and seat; mark exam attendance once faculty start the exam."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color:#92400e; background:#fffbeb; border:1px solid #fde68a; padding:8px;")
        root.addWidget(note)

        credit_label = QLabel(
            f'Created and Developed by {FOOTER_NAME} | '
            f'<a href="mailto:{KLU_EMAIL}" style="color:#475569;">{KLU_EMAIL}</a>'
        )
        credit_label.setOpenExternalLinks(True)
        credit_label.setWordWrap(True)
        credit_label.setStyleSheet("color:#475569;")
        root.addWidget(credit_label)

        version_label = QLabel(f"{SHORT_NAME} {__version__} | {FULL_NAME}")
        version_label.setWordWrap(True)
        version_label.setStyleSheet("color:#64748b;")
        root.addWidget(version_label)

        self.statusBar().showMessage("Ready")
        self._set_connection("Not checked", False)
        self._render_student()

    def _build_info_dialog(self, title: str, html: str, *, show_logo: bool = False) -> QDialog:
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setMinimumSize(540, 440)
        layout = QVBoxLayout(dialog)
        if show_logo and LOGO_PATH.exists():
            logo = QLabel()
            pixmap = QPixmap(str(LOGO_PATH))
            logo.setPixmap(pixmap.scaled(280, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            logo.setAlignment(Qt.AlignCenter)
            layout.addWidget(logo)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setHtml(html)
        layout.addWidget(browser, 1)
        close_button = QPushButton("Close")
        close_button.clicked.connect(dialog.accept)
        button_row = QHBoxLayout()
        button_row.addStretch(1)
        button_row.addWidget(close_button)
        layout.addLayout(button_row)
        return dialog

    def _show_about(self) -> None:
        self._build_info_dialog(f"About {SHORT_NAME}", build_about_html(), show_logo=True).exec()

    def _show_privacy(self) -> None:
        self._build_info_dialog(f"Privacy Policy — {SHORT_NAME}", build_privacy_html()).exec()

    def _show_contact(self) -> None:
        self._build_info_dialog(f"Contact — {SHORT_NAME}", build_contact_html()).exec()

    def _toggle_password_visibility(self) -> None:
        if self.student_password_edit.echoMode() == QLineEdit.Password:
            self.student_password_edit.setEchoMode(QLineEdit.Normal)
            self.password_toggle_button.setText("Hide")
        else:
            self.student_password_edit.setEchoMode(QLineEdit.Password)
            self.password_toggle_button.setText("Show")

    def _render_student(self) -> None:
        register_no = (self.config.student_register_no or "").strip()
        if self.config.student_token and register_no:
            self.student_label.setText(f"Signed in: {register_no}")
            self.student_login_button.setText("Sign out student")
        else:
            self.student_label.setText("Not signed in")
            self.student_login_button.setText("Sign in as student")

    def _prompt_new_password(self, register_no: str) -> str | None:
        new_password, ok = QInputDialog.getText(
            self,
            "Choose a new password",
            "First sign-in: choose a new password (at least 8 characters,\n"
            "different from your registration number):",
            QLineEdit.Password,
        )
        if not ok:
            return None
        confirm, ok = QInputDialog.getText(
            self, "Confirm new password", "Enter the new password again:", QLineEdit.Password
        )
        if not ok:
            return None
        if len(new_password) < 8:
            QMessageBox.warning(self, SHORT_NAME, "Password must be at least 8 characters.")
            return None
        if new_password != confirm:
            QMessageBox.warning(self, SHORT_NAME, "Passwords do not match.")
            return None
        if new_password.strip() == register_no:
            QMessageBox.warning(self, SHORT_NAME, "New password must be different from your registration number.")
            return None
        return new_password

    def student_sign_in(self) -> None:
        if self.config.student_token:
            self.config.student_token = ""
            self.student_password_edit.clear()
            try:
                save_config(self.config, self.config_file)
            except ConfigError as exc:
                QMessageBox.warning(self, SHORT_NAME, str(exc))
            self._render_student()
            self.statusBar().showMessage("Student signed out")
            self.refresh_status()
            return

        if not self.config.is_configured:
            QMessageBox.warning(self, SHORT_NAME, "Set the lab server first using Change server.")
            return
        register_no = self.student_register_edit.text().strip()
        password = self.student_password_edit.text()
        if not register_no or not password:
            QMessageBox.warning(self, SHORT_NAME, "Enter your registration number and password.")
            return

        try:
            with ClientApi(self.config.server_url, cert_path=self.config.server_cert_path or None) as api:
                result = api.student_login(
                    register_no=register_no,
                    password=password,
                    device_id=self.config.device_id,
                )
                token = str(result.get("access_token") or "")
                if result.get("must_change_password"):
                    new_password = self._prompt_new_password(register_no)
                    if new_password is None:
                        return
                    result = api.student_change_password(
                        token=token,
                        current_password=password,
                        new_password=new_password,
                    )
                    token = str(result.get("access_token") or token)
        except (ApiError, ConfigError) as exc:
            QMessageBox.warning(self, "Sign-in failed", str(exc))
            return

        self.config.student_register_no = register_no
        self.config.student_token = token
        self.student_password_edit.clear()
        try:
            save_config(self.config, self.config_file)
        except ConfigError as exc:
            QMessageBox.warning(self, SHORT_NAME, str(exc))
        self._render_student()
        self.statusBar().showMessage(f"Signed in as {register_no}")
        self.refresh_status()
        self._render_enrollment()

    def _set_connection(self, text: str, ok: bool) -> None:
        self.connection_label.setText(text)
        self.connection_label.setStyleSheet(
            "color:#15803d; font-weight:600;" if ok else "color:#b91c1c; font-weight:600;"
        )

    def _render_enrollment(self) -> None:
        labels = {
            "approved": "Approved",
            "not_enrolled": "Not enrolled",
            "revoked": "Revoked - contact faculty",
            "unknown": "Unknown",
        }
        colors = {
            "approved": "#15803d",
            "not_enrolled": "#b45309",
            "revoked": "#b91c1c",
        }
        text = labels.get(self.enrollment_status, self.enrollment_status.replace("_", " ").title())
        self.enrollment_label.setText(text)
        self.enrollment_label.setStyleSheet(
            f"color:{colors.get(self.enrollment_status, '#475569')}; font-weight:600;"
        )
        self.enroll_button.setEnabled(self.enrollment_status != "revoked")

    def _update_title(self) -> None:
        self.setWindowTitle(window_title(self.config.lab_id or None))

    def refresh_status(self) -> None:
        if not self.config.is_configured:
            self._set_connection("Not configured - click Change server", False)
            self.enrollment_status = "unknown"
            self._render_enrollment()
            return

        try:
            with ClientApi(self.config.server_url, cert_path=self.config.server_cert_path or None) as api:
                health = api.health()
                client_config = api.config()
                try:
                    sem = api.semester_status()
                    self.semester_locked = bool(sem.get("locked"))
                except ApiError:
                    self.semester_locked = bool(health.get("semester_locked"))

                new_lab = str(client_config.get("lab_id") or "")
                if new_lab and new_lab != self.config.lab_id:
                    self.config.lab_id = new_lab
                    save_config(self.config, self.config_file)

                try:
                    device = api.device_status(self.config.device_id)
                    self.enrollment_status = str(device.get("status") or "unknown")
                except ApiError as exc:
                    self.enrollment_status = "not_enrolled" if "HTTP 404" in str(exc) else "unknown"

                session_data: dict[str, object] = {}
                exam_data: dict[str, object] = {}
                if self.enrollment_status == "approved":
                    try:
                        session_data = api.me_session(
                            self.config.device_id,
                            token=self.config.student_token or None,
                        )
                    except ApiError:
                        session_data = {}
                    try:
                        exam_data = api.current_exam(
                            self.config.device_id,
                            token=self.config.student_token or None,
                        )
                    except ApiError:
                        exam_data = {}
        except (ApiError, ConfigError) as exc:
            self._set_connection(f"Offline - {exc}", False)
            self.enrollment_status = "unknown"
            self._render_enrollment()
            return

        ok = str(health.get("status")) == "ok" and not self.semester_locked
        if self.semester_locked:
            self._set_connection("Semester ended - this software build has stopped. Install the new semester software.", False)
            self.session_label.setText("Semester expired - new software required")
        else:
            self._set_connection(f"Connected ({health.get('status', 'unknown')})" if ok else "Server degraded", ok)
        self.server_label.setText(self.config.server_url)
        lab_text = self.config.lab_id or "-"
        if client_config.get("lab_name"):
            lab_text = f"{lab_text} - {client_config['lab_name']}"
        self.lab_label.setText(str(lab_text))
        self.device_label.setText(self.config.device_id)
        self._render_enrollment()
        self._render_session(session_data)
        self._render_exam(exam_data)
        self._update_title()
        self.statusBar().showMessage(f"Last checked (IST) {datetime.now(IST):%d %b %I:%M %p}")

    def _render_session(self, data: dict[str, object]) -> None:
        if self.semester_locked:
            self.current_session_id = None
            self.session_label.setText("Semester expired - new software required")
            self.allocation_label.setText("-")
            self.attendance_label.setText("-")
            self.attendance_button.setEnabled(False)
            return
        session = data.get("session")
        allocation = data.get("allocation")
        attendance = data.get("attendance")

        self.current_session_id = None
        if isinstance(session, dict):
            try:
                self.current_session_id = int(session.get("id"))
            except (TypeError, ValueError):
                self.current_session_id = None
            exam = " (Exam)" if session.get("exam_mode") else ""
            self.session_label.setText(f"{session.get('title', 'Session')} - {session.get('status', '?')}{exam}")
        else:
            self.session_label.setText("No active session")

        if isinstance(allocation, dict):
            self.allocation_label.setText(str(allocation.get("computer_name") or allocation.get("computer_id") or "-"))
        else:
            self.allocation_label.setText("-")

        if isinstance(attendance, dict):
            self.attendance_label.setText(str(attendance.get("status", "marked")).title())
        else:
            self.attendance_label.setText("Not marked")

        self.attendance_button.setEnabled(
            not self.semester_locked
            and self.current_session_id is not None
            and isinstance(allocation, dict)
            and not isinstance(attendance, dict)
        )

    def _render_exam(self, data: dict[str, object]) -> None:
        self.current_exam_id = None
        if self.semester_locked:
            self.exam_label.setText("Semester expired - new software required")
            self.exam_attendance_button.setEnabled(False)
            return
        exam = data.get("exam") if isinstance(data, dict) else None
        allocation = data.get("allocation") if isinstance(data, dict) else None
        attendance = data.get("attendance") if isinstance(data, dict) else None
        if not isinstance(exam, dict):
            self.exam_label.setText("No active examination")
            self.exam_attendance_button.setEnabled(False)
            return
        try:
            self.current_exam_id = int(exam.get("id"))
        except (TypeError, ValueError):
            self.current_exam_id = None
        title = str(exam.get("title") or "Examination")
        course = str(exam.get("course_code") or "").strip()
        text = f"{title} ({course})" if course else title
        if isinstance(allocation, dict):
            seat = str(allocation.get("seat_label") or "").strip()
            computer_name = str(allocation.get("computer_name") or "").strip()
            details = seat or computer_name
            if details:
                text += f" — Seat/PC: {details}"
        if isinstance(attendance, dict):
            text += f" — {str(attendance.get('status', 'marked')).title()}"
        self.exam_label.setText(text)
        self.exam_attendance_button.setEnabled(
            not self.semester_locked
            and self.current_exam_id is not None
            and isinstance(allocation, dict)
            and not isinstance(attendance, dict)
        )

    def mark_exam_attendance(self) -> None:
        if self.current_exam_id is None:
            QMessageBox.warning(self, SHORT_NAME, "There is no active examination to mark.")
            return
        try:
            with ClientApi(self.config.server_url, cert_path=self.config.server_cert_path or None) as api:
                result = api.mark_exam_attendance(
                    device_id=self.config.device_id,
                    exam_session_id=self.current_exam_id,
                    status="present",
                    token=self.config.student_token or None,
                )
        except (ApiError, ConfigError) as exc:
            QMessageBox.warning(self, "Exam attendance failed", str(exc))
            return
        self.statusBar().showMessage(str(result.get("message") or "Exam attendance marked"))
        QMessageBox.information(self, "Exam attendance marked", str(result.get("message") or "Exam attendance recorded."))
        self.refresh_status()

    def mark_attendance(self) -> None:
        if self.current_session_id is None:
            QMessageBox.warning(self, SHORT_NAME, "There is no active session to mark.")
            return
        try:
            with ClientApi(self.config.server_url, cert_path=self.config.server_cert_path or None) as api:
                result = api.mark_attendance(
                    device_id=self.config.device_id,
                    session_id=self.current_session_id,
                    status="present",
                    token=self.config.student_token or None,
                )
        except (ApiError, ConfigError) as exc:
            QMessageBox.warning(self, "Attendance failed", str(exc))
            return

        self.statusBar().showMessage(str(result.get("message") or "Attendance marked"))
        QMessageBox.information(self, "Attendance marked", str(result.get("message") or "Attendance recorded."))
        self.refresh_status()

    def enroll(self) -> None:
        if not self.config.is_configured:
            QMessageBox.warning(self, SHORT_NAME, "Set the lab server first using Change server.")
            return

        code = self.code_edit.text().strip() or None
        try:
            with ClientApi(self.config.server_url, cert_path=self.config.server_cert_path or None) as api:
                result = api.enroll(
                    device_id=self.config.device_id,
                    device_name=self.config.device_name,
                    os_info=os_info(),
                    app_version=__version__,
                    enrollment_code=code,
                )
                api.heartbeat(self.config.device_id)
        except (ApiError, ConfigError) as exc:
            QMessageBox.warning(self, "Enrollment failed", str(exc))
            return

        self.enrollment_status = str(result.get("status") or "approved")
        self.code_edit.clear()
        self._render_enrollment()
        self.statusBar().showMessage("This PC is enrolled")
        QMessageBox.information(self, "Enrollment complete", str(result.get("message") or "This PC is enrolled."))

    def open_setup(self) -> None:
        dialog = SetupDialog(self.config, self.config_file, self)
        if dialog.exec():
            self.config = load_config(self.config_file)
            self._update_title()
            self.refresh_status()

    def open_config_folder(self) -> None:
        target = self.config_file or config_path()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target.parent)))
