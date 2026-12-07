from __future__ import annotations

from PySide6.QtCore import (
    QDateTime,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from serial_vision.application_service import SerialVisionService
from serial_vision.ui.buttons import button
from serial_vision.ui.pages.base import Page


class ApiPage(Page):
    configure_requested = Signal()

    def __init__(
        self, service: SerialVisionService, locale: str, parent: QWidget | None = None
    ) -> None:
        super().__init__(service, locale, parent)
        self.install(self.api_integrations())
        self.management_allowed = False

    def api_integrations(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.tabs = QTabWidget()
        tabs = self.tabs
        layout.addWidget(tabs)
        tabs.addTab(self.overview(), self.translate("api_overview"))
        keys_page = QWidget()
        keys_layout = QVBoxLayout(keys_page)
        self.api_keys_table = self.table(
            [
                self.translate("profile_name"),
                self.translate("note"),
                self.translate("api_key_prefix"),
                self.translate("api_rate"),
                self.translate("expires_at"),
                self.translate("api_status"),
            ]
        )
        keys_layout.addWidget(self.api_keys_table)
        actions = QHBoxLayout()
        issue = button(keys_page, "save", self.translate("issue_api_key"))
        issue.clicked.connect(self.issue_api_key)
        revoke = button(keys_page, "delete", self.translate("revoke_api_key"))
        revoke.clicked.connect(self.revoke_selected_api_key)
        refresh = button(keys_page, "refresh", self.translate("refresh"))
        refresh.clicked.connect(self.refresh_api_integration)
        actions.addWidget(issue)
        actions.addWidget(revoke)
        actions.addWidget(refresh)
        actions.addStretch()
        keys_layout.addLayout(actions)
        tabs.addTab(keys_page, self.translate("api_keys"))
        audit_page = QWidget()
        audit_layout = QVBoxLayout(audit_page)
        self.api_audit_table = self.table(
            [
                self.translate("date_time"),
                self.translate("profile_name"),
                self.translate("method"),
                self.translate("path"),
                self.translate("status"),
            ]
        )
        audit_layout.addWidget(self.api_audit_table)
        audit_refresh = button(audit_page, "refresh", self.translate("refresh"))
        audit_refresh.clicked.connect(self.refresh_api_integration)
        audit_layout.addWidget(audit_refresh)
        tabs.addTab(audit_page, self.translate("api_audit"))
        return page

    def overview(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content.setObjectName("apiOverview")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        title = QLabel(self.translate("api_integrations"))
        title.setObjectName("apiTitle")
        layout.addWidget(title)
        intro = QLabel(self.translate("api_intro"))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        connection = QGroupBox(self.translate("api_connection"))
        form = QFormLayout(connection)
        self.runtime_status = QLabel()
        self.runtime_status.setWordWrap(True)
        form.addRow(self.translate("api_status"), self.runtime_status)
        self.base_url = QLineEdit()
        self.base_url.setReadOnly(True)
        form.addRow(self.translate("api_base_url"), self.base_url)
        self.configure_button = button(connection, "settings", self.translate("api_configure"))
        self.configure_button.clicked.connect(self.configure_requested.emit)
        form.addRow(self.configure_button)
        layout.addWidget(connection)
        steps = QGroupBox(self.translate("api_quick_start"))
        steps_layout = QVBoxLayout(steps)
        for key in ("api_step_enable", "api_step_key", "api_step_request"):
            label = QLabel(self.translate(key))
            label.setWordWrap(True)
            steps_layout.addWidget(label)
        self.access_hint = QLabel()
        self.access_hint.setWordWrap(True)
        steps_layout.addWidget(self.access_hint)
        layout.addWidget(steps)
        examples = QGroupBox(self.translate("api_examples"))
        example_layout = QVBoxLayout(examples)
        self.example_choice = QComboBox()
        for key, path in (
            ("api_example_health", "health"),
            ("api_example_models", "models"),
            ("api_example_equipment", "equipment"),
            ("api_example_schema", "openapi.json"),
        ):
            self.example_choice.addItem(self.translate(key), path)
        self.example_choice.setAccessibleName(self.translate("api_examples"))
        example_layout.addWidget(self.example_choice)
        self.request_example = QTextEdit()
        self.request_example.setObjectName("apiRequestExample")
        self.request_example.setReadOnly(True)
        self.request_example.setAccessibleName(self.translate("api_examples"))
        example_layout.addWidget(self.request_example)
        copy = button(examples, "copy", self.translate("api_copy_request"))
        copy.clicked.connect(
            lambda: QApplication.clipboard().setText(self.request_example.toPlainText())
        )
        example_layout.addWidget(copy, alignment=Qt.AlignmentFlag.AlignLeft)
        self.example_choice.currentIndexChanged.connect(self.update_example)
        layout.addWidget(examples)
        security = QLabel(self.translate("api_security_hint"))
        security.setWordWrap(True)
        layout.addWidget(security)
        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def update_example(self, *_args: object) -> None:
        path = str(self.example_choice.currentData())
        authorization = (
            "" if path in {"health", "openapi.json"} else ' -H "Authorization: Bearer <TOKEN>"'
        )
        self.request_example.setPlainText(f'curl "{self.base_url.text()}/{path}"{authorization}')

    def set_access(self, allowed: bool, running: bool, shared: bool = False) -> None:
        self.management_allowed = allowed and self.service.api_enabled()
        self.configure_button.setEnabled(allowed)
        self.base_url.setText(f"http://127.0.0.1:{self.service.api_port()}/api/v1")
        self.runtime_status.setText(self.translate("api_running" if running else "api_stopped"))
        self.access_hint.setText(self.translate("api_shared_hint" if shared else "api_access_hint"))
        for index in (1, 2):
            self.tabs.setTabEnabled(index, self.management_allowed)
        if self.management_allowed:
            self.refresh_api_integration()
        else:
            self.tabs.setCurrentIndex(0)
            self.api_keys_table.setRowCount(0)
            self.api_audit_table.setRowCount(0)
            for dialog in self.findChildren(QDialog):
                dialog.reject()
        self.update_example()

    def refresh_api_integration(self) -> None:
        if not self.management_allowed:
            return
        keys = self.service.api_keys()
        self.api_keys_table.setRowCount(len(keys))
        for row, key in enumerate(keys):
            status = (
                self.translate("api_revoked") if key["revoked_at"] else self.translate("api_active")
            )
            self.fill(
                self.api_keys_table,
                row,
                [
                    key["name"],
                    key["note"],
                    key["token_prefix"],
                    self.rate_label(int(key["min_interval_ms"])),
                    key["expires_at"] or self.translate("never"),
                    status,
                ],
            )
            self.cell_item(self.api_keys_table, row, 0).setData(Qt.ItemDataRole.UserRole, key["id"])
        audit = self.service.api_audit()
        self.api_audit_table.setRowCount(len(audit))
        for row, entry in enumerate(audit):
            self.fill(
                self.api_audit_table,
                row,
                [
                    self.service.display_time(entry["requested_at"]),
                    entry["key_name"] or "—",
                    entry["method"],
                    entry["path"],
                    entry["status"],
                ],
            )

    def rate_label(self, value: int) -> str:
        return {
            200: self.translate("api_rate_5"),
            500: self.translate("api_rate_2"),
            1000: self.translate("api_rate_1"),
            2000: self.translate("api_rate_half"),
        }[value]

    def issue_api_key(self) -> None:
        if not self.management_allowed:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.translate("issue_api_key"))
        form = QFormLayout(dialog)
        name = QLineEdit()
        note = QLineEdit()
        rate = QComboBox()
        [
            rate.addItem(label, value)
            for label, value in (
                (self.translate("api_rate_5"), 200),
                (self.translate("api_rate_2"), 500),
                (self.translate("api_rate_1"), 1000),
                (self.translate("api_rate_half"), 2000),
            )
        ]
        expires = QCheckBox(self.translate("api_key_expiry"))
        expiry = QDateTimeEdit(QDateTime.currentDateTime().addDays(30))
        expiry.setCalendarPopup(True)
        expiry.setEnabled(False)
        expires.toggled.connect(expiry.setEnabled)
        form.addRow(self.translate("profile_name"), name)
        form.addRow(self.translate("note"), note)
        form.addRow(self.translate("api_rate"), rate)
        form.addRow(expires)
        form.addRow(self.translate("expires_at"), expiry)
        create = button(dialog, "save", self.translate("issue_api_key"))
        create.clicked.connect(dialog.accept)
        form.addRow(create)
        if dialog.exec() != QDialog.DialogCode.Accepted or not self.management_allowed:
            return
        try:
            token = self.service.issue_api_key(
                name.text(),
                note.text(),
                expiry.dateTime().toString(Qt.DateFormat.ISODate) if expires.isChecked() else None,
                int(rate.currentData()),
            )
        except ValueError as error:
            QMessageBox.warning(self, self.translate("error"), self.translate(str(error)))
            return
        result = QDialog(self)
        result.setWindowTitle(self.translate("api_key_created"))
        result_form = QVBoxLayout(result)
        result_form.addWidget(QLabel(self.translate("api_key_once")))
        value = QTextEdit(token)
        value.setReadOnly(True)
        result_form.addWidget(value)
        copy = button(result, "copy", self.translate("copy"))
        copy.clicked.connect(lambda: QApplication.clipboard().setText(value.toPlainText()))
        result_form.addWidget(copy)
        result.exec()
        value.clear()
        self.refresh_api_integration()

    def revoke_selected_api_key(self) -> None:
        if not self.management_allowed:
            return
        item = self.api_keys_table.item(self.api_keys_table.currentRow(), 0)
        if (
            item
            and QMessageBox.question(
                self, self.translate("confirm"), self.translate("revoke_api_key_confirm")
            )
            == QMessageBox.StandardButton.Yes
        ):
            self.service.revoke_api_key(item.data(Qt.ItemDataRole.UserRole))
            self.refresh_api_integration()
