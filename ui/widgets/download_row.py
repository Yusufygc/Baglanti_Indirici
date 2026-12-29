from __future__ import annotations

import os
from datetime import datetime

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)

from core.domain import DownloadJob, DownloadMode, JobStatus
from core.platform.registry import default_registry
from ui.assets.icons import IconManager
from ui.themeing.theme import THEMES


def _looks_like_url(value: str) -> bool:
    lowered = (value or "").strip().lower()
    return lowered.startswith(("http://", "https://", "www.", "youtu.be/"))


def _display_title(job: DownloadJob) -> str:
    is_active = job.status in (JobStatus.QUEUED, JobStatus.RUNNING)
    if job.title and not _looks_like_url(job.title):
        return job.title
    if job.options.filename:
        return job.options.filename
    if job.output_path and os.path.isfile(job.output_path):
        return os.path.basename(job.output_path)
    if is_active:
        return job.normalized_url
    return f"{job.platform} indirimi"


def _mode_label(job: DownloadJob) -> str:
    if job.options.is_playlist:
        return "Playlist"
    if job.options.mode == DownloadMode.AUDIO.value:
        return "MP3"
    return "MP4"


def _format_finish_time(iso_value: str | None) -> str:
    if not iso_value:
        return ""
    try:
        dt = datetime.fromisoformat(iso_value).astimezone()
        return dt.strftime("%H:%M")
    except ValueError:
        return ""


class DownloadRowCard(QFrame):
    """Tek bir indirme/geçmiş işini sabit yükseklikte gösteren kompakt kart."""

    def __init__(
        self,
        job: DownloadJob,
        on_cancel=None,
        on_retry=None,
        on_open_folder=None,
        theme_name: str = "dark",
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("downloadRow")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._job = job
        self._theme_name = theme_name
        self._full_title = ""
        self._full_meta = ""
        self._on_cancel = on_cancel
        self._on_retry = on_retry
        self._on_open_folder = on_open_folder

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 12, 0)
        root.setSpacing(12)

        self._accent_strip = QFrame(self)
        self._accent_strip.setFixedWidth(3)
        self._accent_strip.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        root.addWidget(self._accent_strip)

        body = QVBoxLayout()
        body.setContentsMargins(0, 10, 0, 10)
        body.setSpacing(5)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)

        self.title_label = QLabel()
        self.title_label.setObjectName("rowTitle")
        self.title_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        top_row.addWidget(self.title_label, 1)

        self.mode_badge = QLabel()
        self.mode_badge.setObjectName("rowBadge")
        self.mode_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self.mode_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        body.addLayout(top_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("rowProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        body.addWidget(self.progress_bar)

        self.meta_label = QLabel()
        self.meta_label.setObjectName("rowMeta")
        self.meta_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        body.addWidget(self.meta_label)

        root.addLayout(body, 1)

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(4)

        self.btn_cancel = QPushButton()
        self.btn_cancel.setObjectName("rowDangerIconButton")
        self.btn_cancel.setFixedSize(30, 30)
        self.btn_cancel.setIconSize(QSize(14, 14))
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setToolTip("İptal et")
        self.btn_cancel.clicked.connect(self._handle_cancel)
        actions.addWidget(self.btn_cancel)

        self.btn_folder = QPushButton()
        self.btn_folder.setObjectName("rowIconButton")
        self.btn_folder.setFixedSize(30, 30)
        self.btn_folder.setIconSize(QSize(15, 15))
        self.btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_folder.setToolTip("Klasörde Göster")
        self.btn_folder.clicked.connect(self._handle_open_folder)
        actions.addWidget(self.btn_folder)

        self.btn_retry = QPushButton()
        self.btn_retry.setObjectName("rowIconButton")
        self.btn_retry.setFixedSize(30, 30)
        self.btn_retry.setIconSize(QSize(14, 14))
        self.btn_retry.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_retry.setToolTip("Tekrar İndir")
        self.btn_retry.clicked.connect(self._handle_retry)
        actions.addWidget(self.btn_retry)

        root.addLayout(actions, 0)

        self._last_strip_color = ""
        self._last_meta_object = "rowMeta"
        self.apply_theme(self._theme_name)
        self.update_job(job)

    def apply_theme(self, theme_name: str) -> None:
        self._theme_name = theme_name
        t = THEMES.get(theme_name, THEMES["dark"])
        self.btn_cancel.setIcon(IconManager.get("close", t["text_muted"], 14))
        self.btn_folder.setIcon(IconManager.get("folder_open", t["accent"], 15))
        self.btn_retry.setIcon(IconManager.get("retry", t["text_muted"], 14))

    def _handle_cancel(self) -> None:
        if self._on_cancel:
            self._on_cancel(self._job.id)

    def _handle_retry(self) -> None:
        if self._on_retry:
            self._on_retry(self._job.id)

    def _handle_open_folder(self) -> None:
        if self._on_open_folder and self._job.output_path:
            self._on_open_folder(self._job.output_path)

    def _apply_elided_texts(self) -> None:
        title_width = max(self.title_label.width(), 180)
        elided_title = QFontMetrics(self.title_label.font()).elidedText(
            self._full_title, Qt.TextElideMode.ElideRight, title_width
        )
        self.title_label.setText(elided_title)
        self.title_label.setToolTip(self._full_title if elided_title != self._full_title else "")

        meta_width = max(self.meta_label.width(), 180)
        elided_meta = QFontMetrics(self.meta_label.font()).elidedText(
            self._full_meta, Qt.TextElideMode.ElideRight, meta_width
        )
        self.meta_label.setText(elided_meta)
        self.meta_label.setToolTip(self._full_meta if elided_meta != self._full_meta else "")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_elided_texts()

    def update_job(self, job: DownloadJob) -> None:
        self._job = job

        strip_color = default_registry.color_for(job.platform)
        if strip_color != self._last_strip_color:
            self._accent_strip.setStyleSheet(
                f"background-color: {strip_color}; border: none; border-radius: 2px;"
            )
            self._last_strip_color = strip_color

        self._full_title = _display_title(job)
        self.mode_badge.setText(_mode_label(job))

        is_running = job.status == JobStatus.RUNNING
        is_queued = job.status == JobStatus.QUEUED
        is_completed = job.status == JobStatus.COMPLETED
        is_failed = job.status == JobStatus.FAILED

        self.progress_bar.setVisible(is_running)
        if is_running:
            self.progress_bar.setValue(max(0, min(100, int(job.progress_percent))))

        target_meta_object = "rowMeta"
        if is_running:
            self._full_meta = f"%{job.progress_percent}  •  {job.status_message}"
        elif is_queued:
            self._full_meta = f"{job.platform}  •  Kuyrukta bekliyor…"
        elif is_completed:
            finish_time = _format_finish_time(job.finished_at)
            time_suffix = f"  •  {finish_time}" if finish_time else ""
            self._full_meta = f"{job.platform}  •  Tamamlandı{time_suffix}"
        elif is_failed:
            target_meta_object = "rowMetaError"
            self._full_meta = job.error_message or job.status_message or "İndirme başarısız."
        else:
            self._full_meta = f"{job.platform}  •  {job.status_message}"

        if target_meta_object != self._last_meta_object:
            self.meta_label.setObjectName(target_meta_object)
            self.meta_label.style().unpolish(self.meta_label)
            self.meta_label.style().polish(self.meta_label)
            self._last_meta_object = target_meta_object

        self.btn_cancel.setVisible(is_queued or is_running)
        self.btn_folder.setVisible(is_completed and bool(job.output_path))
        self.btn_retry.setVisible(is_completed or is_failed)

        self._apply_elided_texts()
