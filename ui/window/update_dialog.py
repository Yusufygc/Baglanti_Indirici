"""Uygulama içi güncelleme iletişim penceresi (GitHub Releases)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from core.update.app_update_service import (
    AppUpdateError,
    InstallerBlockedError,
    UpdateInfo,
    launch_installer,
    skip_update_version,
)
from core.update.app_update_worker import AppUpdateDownloadWorker

_RETRY_INTERVAL_MS = 15_000
_MAX_RETRIES = 40


class AppUpdateDialog(QDialog):
    quit_requested = Signal()

    def __init__(self, info: UpdateInfo, parent=None):
        super().__init__(parent)
        self.info = info
        self._installer_path: Path | None = None
        self._download_worker: AppUpdateDownloadWorker | None = None
        self._retry_count = 0
        self._retry_timer = QTimer(self)
        self._retry_timer.setInterval(_RETRY_INTERVAL_MS)
        self._retry_timer.timeout.connect(self._try_launch)

        self.setWindowTitle(f"Yeni Sürüm Mevcut — v{info.version}")
        self.resize(460, 320)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        title = QLabel(f"Bağlantı İndirici v{info.version} hazır")
        title.setStyleSheet("font-size: 15px; font-weight: 700;")
        layout.addWidget(title)

        self._status = QLabel("Güncellemeyi indirip sessizce kurabilirsiniz.")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

        notes = QPlainTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText(info.notes or "Sürüm notu belirtilmemiş.")
        layout.addWidget(notes, 1)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(6)
        self._progress.hide()
        layout.addWidget(self._progress)

        row = QHBoxLayout()
        row.setSpacing(8)

        self._btn_release_page = QPushButton("Sürüm Sayfası")
        self._btn_release_page.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(self.info.html_url))
        )
        self._btn_release_page.hide()
        row.addWidget(self._btn_release_page)

        self._btn_show_file = QPushButton("Klasörde Göster")
        self._btn_show_file.clicked.connect(self._reveal_installer)
        self._btn_show_file.hide()
        row.addWidget(self._btn_show_file)

        self._btn_skip = QPushButton("Bu Sürümü Atla")
        self._btn_skip.clicked.connect(self._on_skip)
        row.addWidget(self._btn_skip)

        row.addStretch(1)

        self._btn_later = QPushButton("Daha Sonra")
        self._btn_later.clicked.connect(self.reject)
        row.addWidget(self._btn_later)

        self._btn_stop_wait = QPushButton("Beklemeyi Bırak")
        self._btn_stop_wait.clicked.connect(self._stop_waiting)
        self._btn_stop_wait.hide()
        row.addWidget(self._btn_stop_wait)

        self._btn_update = QPushButton("Güncelle")
        self._btn_update.setDefault(True)
        self._btn_update.clicked.connect(self._start_download)
        row.addWidget(self._btn_update)

        layout.addLayout(row)

    def _on_skip(self) -> None:
        skip_update_version(self.info.version)
        self.reject()

    def _start_download(self) -> None:
        self._btn_update.setEnabled(False)
        self._btn_skip.hide()
        self._btn_later.hide()
        self._progress.setValue(0)
        self._progress.show()
        self._status.setText("Kurulum dosyası indiriliyor ve doğrulanıyor…")
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        self.show()

        self._download_worker = AppUpdateDownloadWorker(self.info)
        self._download_worker.signals.progress.connect(self._progress.setValue)
        self._download_worker.signals.completed.connect(self._on_downloaded)
        self._download_worker.signals.error.connect(self._on_download_error)
        self._download_worker.start()

    def _on_downloaded(self, path_str: str) -> None:
        self._installer_path = Path(path_str)
        self._progress.setValue(100)
        self._try_launch()

    def _on_download_error(self, message: str) -> None:
        self._progress.hide()
        self._status.setText(f"İndirme başarısız: {message}")
        self._btn_update.setEnabled(True)
        self._btn_later.show()
        self._btn_release_page.show()
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, True)
        self.show()

    def _try_launch(self) -> None:
        if self._installer_path is None:
            return
        try:
            launch_installer(self._installer_path)
            self._retry_timer.stop()
            self._status.setText("Kurulum başlatıldı; uygulama kapanıyor…")
            self.quit_requested.emit()
            self.accept()
        except InstallerBlockedError:
            self._retry_count += 1
            if self._retry_count >= _MAX_RETRIES:
                self._stop_waiting()
                return
            self._status.setText(
                f"Windows bekleniyor… ({self._retry_count}/{_MAX_RETRIES}) "
                "Engel kalktığında kurulum otomatik başlayacak."
            )
            self._btn_stop_wait.show()
            if not self._retry_timer.isActive():
                self._retry_timer.start()
        except AppUpdateError as exc:
            self._retry_timer.stop()
            self._status.setText(f"Kurulum başlatılamadı: {exc}")
            self._btn_later.show()
            self._btn_show_file.show()
            self._btn_release_page.show()

    def _stop_waiting(self) -> None:
        self._retry_timer.stop()
        self._btn_stop_wait.hide()
        self._status.setText(
            "Windows kurulum dosyasını engelledi. Dosyayı klasörden elle çalıştırabilirsiniz."
        )
        self._btn_show_file.show()
        self._btn_release_page.show()
        self._btn_later.show()
        self._reveal_installer()

    def _reveal_installer(self) -> None:
        if self._installer_path is not None and self._installer_path.exists():
            subprocess.Popen(["explorer", f"/select,{self._installer_path}"])
