import os
import sys

from PySide6.QtCore import QSize, Qt, QUrl, Slot
from PySide6.QtGui import QColor, QDesktopServices, QFontMetrics, QPalette
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.domain import JobStatus
from core.platform.registry import default_registry
from core.platform.service import PlatformService
from core.settings import load_theme, save_theme
from ui.assets.icons import IconManager
from ui.themeing.styles import StyleManager
from ui.themeing.theme import THEMES
from ui.widgets.components import ModernButton, ModernInput, SegmentControl
from ui.widgets.download_row import DownloadRowCard
from ui.window.compact_bubble import CompactBubble
from ui.window.controller import MainWindowController
from version import __version__


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bağlantı İndirici")
        self.setWindowIcon(IconManager.app_icon())
        self.setGeometry(200, 80, 680, 700)
        self.setMinimumSize(600, 560)

        self.download_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        self.controller = MainWindowController(self)
        self.queue_rows: dict[str, DownloadRowCard] = {}
        self._rendered_rows: dict[str, DownloadRowCard] = {}
        self._rendered_row_ids: list[str] = []
        self._active_jobs: list = []
        self._history_jobs: list = []
        self._active_tab = "all"
        self._theme_name = load_theme()
        self._compact_bubble: CompactBubble | None = None
        self._app_update_timer = None
        self._app_update_worker = None
        self._last_status_key: tuple[str, bool, int] | None = None
        self._last_status_error: bool | None = None

        self._init_ui()
        self._apply_theme()
        self.render_history(self.controller.list_history())
        self.controller.check_for_yt_dlp_update()

    def showEvent(self, event):
        super().showEvent(event)
        self._apply_dark_title_bar()

    def closeEvent(self, event):
        if self._app_update_timer is not None and self._app_update_timer.isActive():
            self._app_update_timer.stop()
        if self._compact_bubble is not None:
            self._compact_bubble.close()
        self.controller.shutdown()
        worker = self._app_update_worker
        if worker is not None and worker.isRunning() and not worker.wait(3000):
            worker.terminate()
            worker.wait(1000)
        self._app_update_worker = None
        super().closeEvent(event)

    def _apply_dark_title_bar(self) -> None:
        if not sys.platform.startswith("win"):
            return
        try:
            import ctypes

            hwnd = int(self.winId())
            value = ctypes.c_int(1 if self._theme_name == "dark" else 0)
            for attribute in (20, 19):
                result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd,
                    attribute,
                    ctypes.byref(value),
                    ctypes.sizeof(value),
                )
                if result == 0:
                    break
        except (OSError, AttributeError):
            pass

    # ------------------------------------------------------------------ #
    #  LAYOUT KURULUMU (SABİT İSKELET — SIFIR ZIPLAMA)
    # ------------------------------------------------------------------ #

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._create_command_section())

        panel_wrapper = QWidget()
        panel_wrapper_layout = QVBoxLayout(panel_wrapper)
        panel_wrapper_layout.setContentsMargins(20, 0, 20, 12)
        panel_wrapper_layout.setSpacing(0)
        panel_wrapper_layout.addWidget(self._create_activity_panel(), 1)
        root.addWidget(panel_wrapper, 1)

        root.addWidget(self._create_status_bar())

    def _create_command_section(self) -> QWidget:
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(10)

        utility_row = QHBoxLayout()
        utility_row.setContentsMargins(0, 0, 0, 0)
        utility_row.setSpacing(8)
        utility_row.addStretch(1)

        self.btn_instagram_login = QPushButton(self._instagram_button_label())
        self.btn_instagram_login.setObjectName("igPillButton")
        self.btn_instagram_login.setFixedHeight(32)
        self.btn_instagram_login.setIconSize(QSize(15, 15))
        self.btn_instagram_login.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_instagram_login.clicked.connect(self._open_instagram_login)
        self._update_instagram_button_state()
        utility_row.addWidget(self.btn_instagram_login)

        self.btn_compact_mode = ModernButton("", "icon", self._enter_compact_mode)
        self.btn_compact_mode.setIconSize(QSize(16, 16))
        self.btn_compact_mode.setToolTip("Kompakt moda küçült")
        utility_row.addWidget(self.btn_compact_mode)

        self.btn_theme_toggle = ModernButton("", "icon", self._on_theme_toggle)
        self.btn_theme_toggle.setIconSize(QSize(16, 16))
        self.btn_theme_toggle.setToolTip("Tema değiştir")
        utility_row.addWidget(self.btn_theme_toggle)

        layout.addLayout(utility_row)

        hero_box = QFrame()
        hero_box.setObjectName("heroInputBox")
        hero_layout = QHBoxLayout(hero_box)
        hero_layout.setContentsMargins(10, 5, 5, 5)
        hero_layout.setSpacing(8)

        self.url_input = ModernInput(placeholder="URL yapıştırın…")
        self.url_input.setObjectName("heroUrlInput")
        self.url_input.textChanged.connect(self._on_url_changed)
        self.url_input.returnPressed.connect(self._start_download)
        hero_layout.addWidget(self.url_input, 1)

        self.platform_badge = QLabel()
        self.platform_badge.setObjectName("platformBadge")
        self.platform_badge.setFixedHeight(22)
        self.platform_badge.hide()
        hero_layout.addWidget(self.platform_badge)

        self.btn_download = ModernButton("İndir", "primary", self._start_download)
        self.btn_download.setEnabled(False)
        hero_layout.addWidget(self.btn_download)

        layout.addWidget(hero_box)

        self.lbl_url_feedback = QLabel("")
        self.lbl_url_feedback.setObjectName("errorText")
        self.lbl_url_feedback.hide()
        layout.addWidget(self.lbl_url_feedback)

        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(8)

        self.format_segment = SegmentControl([
            ("Video", "video"),
            ("Ses (MP3)", "ses"),
            ("Playlist", "playlist"),
        ])
        self.format_segment.selectionChanged.connect(self._on_format_changed)
        toolbar.addWidget(self.format_segment)

        toolbar.addStretch(1)

        self.btn_folder_chip = ModernButton(
            self._folder_chip_label(),
            "chip",
            self._select_directory,
        )
        self.btn_folder_chip.setIconSize(QSize(15, 15))
        self.btn_folder_chip.setToolTip(self.download_dir)
        toolbar.addWidget(self.btn_folder_chip)

        self.btn_filename_toggle = ModernButton("Özel ad", "chip", self._toggle_filename_row)
        self.btn_filename_toggle.setIconSize(QSize(14, 14))
        self.btn_filename_toggle.setProperty("active", False)
        self.btn_filename_toggle.setToolTip("Özel dosya adı belirle")
        toolbar.addWidget(self.btn_filename_toggle)

        layout.addLayout(toolbar)

        self.filename_row = QWidget()
        filename_layout = QHBoxLayout(self.filename_row)
        filename_layout.setContentsMargins(0, 0, 0, 0)
        filename_layout.setSpacing(8)

        self.filename_input = ModernInput("Özel dosya adı (boş bırakılırsa orijinal ad kullanılır)")
        self.filename_input.returnPressed.connect(self._start_download)
        filename_layout.addWidget(self.filename_input, 1)

        self.filename_row.hide()
        layout.addWidget(self.filename_row)

        return section

    def _create_activity_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("activityPanel")
        panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        tab_bar = QFrame()
        tab_bar.setObjectName("activityTabBar")
        tab_layout = QHBoxLayout(tab_bar)
        tab_layout.setContentsMargins(16, 0, 12, 0)
        tab_layout.setSpacing(16)

        self.tab_all = self._make_tab_button("Tümü", "all")
        self.tab_active = self._make_tab_button("Aktif", "active")
        self.tab_history = self._make_tab_button("Geçmiş", "history")
        self._tab_buttons = {
            "all": self.tab_all,
            "active": self.tab_active,
            "history": self.tab_history,
        }

        tab_layout.addWidget(self.tab_all)
        tab_layout.addWidget(self.tab_active)
        tab_layout.addWidget(self.tab_history)
        tab_layout.addStretch(1)

        self.btn_clear_history = ModernButton("Temizle", "link", self._clear_history)
        self.btn_clear_history.hide()
        tab_layout.addWidget(self.btn_clear_history)

        layout.addWidget(tab_bar)

        scroll = QScrollArea()
        scroll.setObjectName("appScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content.setObjectName("scrollContent")
        self.activity_list_layout = QVBoxLayout(content)
        self.activity_list_layout.setContentsMargins(12, 12, 12, 12)
        self.activity_list_layout.setSpacing(8)
        self.activity_list_layout.addStretch(1)

        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        self._update_tab_styles()
        self._update_tab_labels()
        return panel

    def _make_tab_button(self, text: str, key: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("activityTab")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda: self._select_tab(key))
        return btn

    def _create_status_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("statusBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(10)

        self.lbl_status_bar = QLabel("Hazır")
        self.lbl_status_bar.setObjectName("statusBarText")
        self.lbl_status_bar.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        self.btn_yt_dlp_update = ModernButton("Güncelleme Mevcut", "secondary", self._on_update_clicked)
        self.btn_yt_dlp_update.setFixedHeight(22)
        self.btn_yt_dlp_update.hide()

        lbl_ver = QLabel(f"v{__version__}")
        lbl_ver.setObjectName("footerText")

        layout.addWidget(self.lbl_status_bar, 1)
        layout.addWidget(self.btn_yt_dlp_update)
        layout.addWidget(lbl_ver)
        return bar

    # ------------------------------------------------------------------ #
    #  TEMA & ÜST BAR AKSİYONLARI
    # ------------------------------------------------------------------ #

    def _on_theme_toggle(self, *_args) -> None:
        self._theme_name = "light" if self._theme_name == "dark" else "dark"
        save_theme(self._theme_name)
        self._apply_theme()

    def _instagram_button_label(self) -> str:
        from core.instagram import session as ig_session

        return "Instagram Bağlı" if ig_session.has_session() else "Instagram Giriş"

    def _update_instagram_button_state(self) -> None:
        from core.instagram import session as ig_session

        connected = ig_session.has_session()
        t = THEMES[self._theme_name]
        self.btn_instagram_login.setText("Instagram Bağlı" if connected else "Instagram Giriş")
        self.btn_instagram_login.setIcon(
            IconManager.get("instagram", t["success"] if connected else t["text_secondary"], 15)
        )
        self.btn_instagram_login.setProperty("connected", connected)
        self.btn_instagram_login.style().unpolish(self.btn_instagram_login)
        self.btn_instagram_login.style().polish(self.btn_instagram_login)

    def _refresh_instagram_button(self) -> None:
        if hasattr(self, "btn_instagram_login"):
            self._update_instagram_button_state()

    def _open_instagram_login(self, *_args) -> None:
        try:
            from ui.window.instagram_login_dialog import InstagramLoginDialog
        except (ImportError, OSError) as exc:
            self.set_status(f"Giriş özelliği yüklenemedi: {exc}", error=True)
            return
        dialog = InstagramLoginDialog(self)
        result = dialog.exec()
        self._refresh_instagram_button()
        if result == QDialog.DialogCode.Accepted:
            self.set_status("Instagram girişi kaydedildi.")
        else:
            self.set_status("Instagram giriş penceresi kapatıldı.")

    def prompt_instagram_login(self, message: str) -> None:
        """Login duvarına takılınca controller tarafından çağrılır."""
        self.set_status(message, error=True)
        self._refresh_instagram_button()

    def _refresh_icons(self) -> None:
        t = THEMES[self._theme_name]
        theme_icon = "sun" if self._theme_name == "dark" else "moon"
        self.btn_theme_toggle.setIcon(IconManager.get(theme_icon, t["text_secondary"], 16))
        self.btn_compact_mode.setIcon(IconManager.get("compact", t["text_secondary"], 16))
        self.btn_folder_chip.setIcon(IconManager.get("folder", t["accent"], 15))
        self.btn_filename_toggle.setIcon(IconManager.get("edit", t["text_secondary"], 14))
        self.btn_download.setIcon(IconManager.get("download", t["text_button"], 15))
        self.btn_download.setIconSize(QSize(15, 15))
        self._update_instagram_button_state()

    def _apply_theme(self) -> None:
        self.setStyleSheet(StyleManager.get_main_stylesheet(self._theme_name))
        self._refresh_icons()
        self._refresh_input_placeholders()
        self._last_status_error = None
        if hasattr(self, "lbl_status_bar"):
            self._apply_status_color(False)
        for card in self._rendered_rows.values():
            card.apply_theme(self._theme_name)
        if self.isVisible():
            self._apply_dark_title_bar()
        if self._compact_bubble is not None:
            self._compact_bubble.apply_theme(self._theme_name)

    def _refresh_input_placeholders(self) -> None:
        muted = QColor(THEMES[self._theme_name]["text_muted"])
        for line_edit in self.findChildren(ModernInput):
            palette = line_edit.palette()
            palette.setColor(QPalette.ColorRole.PlaceholderText, muted)
            line_edit.setPalette(palette)

    # -- KOMPAKT MOD ----------------------------------------------------- #

    def _enter_compact_mode(self, *_args) -> None:
        if self._compact_bubble is None:
            self._compact_bubble = CompactBubble(self)
            self._compact_bubble.url_submitted.connect(self._handle_compact_url)
            self._compact_bubble.restore_requested.connect(self._exit_compact_mode)
            self._compact_bubble.apply_theme(self._theme_name)
        self.hide()
        self._compact_bubble.show_at_last_position()

    def _exit_compact_mode(self, *_args) -> None:
        if self._compact_bubble is not None:
            self._compact_bubble.hide()
        self.show()
        self.raise_()
        self.activateWindow()

    def _handle_compact_url(self, url: str) -> None:
        self.url_input.setText(url)
        self._start_download()

    def flash_compact_result(self, success: bool) -> None:
        if self._compact_bubble is not None and self._compact_bubble.isVisible():
            self._compact_bubble.flash_result(success)

    # -- YT-DLP GÜNCELLEME ---------------------------------------------- #

    def _on_update_clicked(self, *_args) -> None:
        self.controller.install_yt_dlp_update()

    def show_update_available(self, version: str) -> None:
        self.btn_yt_dlp_update.setText(f"yt-dlp {version} - Güncelle")
        self.btn_yt_dlp_update.show()
        self.set_status("Yeni yt-dlp sürümü mevcut.")

    def show_update_installing(self) -> None:
        self.btn_yt_dlp_update.setText("Güncelleniyor... %0")
        self.btn_yt_dlp_update.setEnabled(False)

    def show_update_progress(self, percent: int) -> None:
        self.btn_yt_dlp_update.setText(f"Güncelleniyor... %{percent}")

    def show_update_installed(self, version: str) -> None:
        self.btn_yt_dlp_update.setText(f"yt-dlp {version} kuruldu - Yeniden başlatın")
        self.btn_yt_dlp_update.setEnabled(False)

    def hide_update_button(self) -> None:
        self.btn_yt_dlp_update.hide()
        self.btn_yt_dlp_update.setEnabled(True)

    # ------------------------------------------------------------------ #
    #  PLATFORM ALGILAMA
    # ------------------------------------------------------------------ #

    def _detect_platform(self, url: str) -> str:
        platform = PlatformService.detect(url)
        if platform in ("Bilinmeyen", "GecersizURL"):
            return ""
        return platform

    def _update_platform_badge(self, platform: str) -> None:
        if not platform:
            self.platform_badge.hide()
            return
        color = default_registry.color_for(platform)
        c = QColor(color)
        bg = f"rgba({c.red()},{c.green()},{c.blue()},32)"
        bdr = f"rgba({c.red()},{c.green()},{c.blue()},90)"
        self.platform_badge.setStyleSheet(
            f"background-color:{bg}; color:{color}; border:1px solid {bdr};"
            f"border-radius:5px; padding:0px 8px; font-size:11px; font-weight:700;"
        )
        self.platform_badge.setText(platform)
        self.platform_badge.show()

    # ------------------------------------------------------------------ #
    #  SEKMELİ AKTİVİTE PANELİ (KUYRUK + GEÇMİŞ)
    # ------------------------------------------------------------------ #

    def is_history_visible(self) -> bool:
        return self._active_tab in ("all", "history")

    def _select_tab(self, tab_key: str) -> None:
        if tab_key not in self._tab_buttons:
            return
        self._active_tab = tab_key
        self._update_tab_styles()
        if tab_key in ("all", "history"):
            self._history_jobs = [
                job for job in self.controller.list_history() if job.status == JobStatus.COMPLETED
            ]
        self._update_tab_labels()
        self._refresh_activity_list()

    def _show_history_page(self) -> None:
        self._select_tab("history")

    def _update_tab_styles(self) -> None:
        for key, btn in self._tab_buttons.items():
            active = key == self._active_tab
            btn.setProperty("active", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _update_tab_labels(self) -> None:
        active_count = len(self._active_jobs)
        history_count = len(self._history_jobs)
        active_ids = {job.id for job in self._active_jobs}
        all_count = active_count + sum(1 for job in self._history_jobs if job.id not in active_ids)

        self.tab_all.setText(f"Tümü ({all_count})" if all_count else "Tümü")
        self.tab_active.setText(f"Aktif ({active_count})" if active_count else "Aktif")
        self.tab_history.setText(f"Geçmiş ({history_count})" if history_count else "Geçmiş")
        self.btn_clear_history.setVisible(
            history_count > 0 and self._active_tab in ("all", "history")
        )

    def render_queue(self, jobs) -> None:
        self._active_jobs = [
            job for job in jobs if job.status in (JobStatus.QUEUED, JobStatus.RUNNING)
        ]
        self._update_tab_labels()
        self._refresh_activity_list()

    def upsert_queue_job(self, job) -> None:
        if job.status in (JobStatus.QUEUED, JobStatus.RUNNING):
            row = self.queue_rows.get(job.id)
            if row is not None:
                row.update_job(job)
                for idx, existing in enumerate(self._active_jobs):
                    if existing.id == job.id:
                        self._active_jobs[idx] = job
                        break
                return
        self.render_queue(self.controller.queue_service.active_jobs())

    def render_history(self, jobs) -> None:
        self._history_jobs = [job for job in jobs if job.status == JobStatus.COMPLETED]
        self._update_tab_labels()
        self._refresh_activity_list()

    def _visible_jobs(self) -> list:
        if self._active_tab == "active":
            return list(self._active_jobs)
        if self._active_tab == "history":
            return list(self._history_jobs)
        active_ids = {job.id for job in self._active_jobs}
        return list(self._active_jobs) + [
            job for job in self._history_jobs if job.id not in active_ids
        ]

    def _refresh_activity_list(self) -> None:
        visible = self._visible_jobs()
        visible_ids = [job.id for job in visible]

        if visible_ids and visible_ids == self._rendered_row_ids:
            for job in visible:
                card = self._rendered_rows.get(job.id)
                if card is not None:
                    card.update_job(job)
            return

        self._clear_activity_layout()
        self.queue_rows.clear()
        self._rendered_rows.clear()
        self._rendered_row_ids = visible_ids

        if not visible:
            self.activity_list_layout.insertWidget(0, self._empty_state_widget())
            return

        for idx, job in enumerate(visible):
            card = DownloadRowCard(
                job,
                on_cancel=self.controller.cancel_download,
                on_retry=self.controller.retry_download,
                on_open_folder=self._open_path,
                theme_name=self._theme_name,
            )
            self._rendered_rows[job.id] = card
            if job.status in (JobStatus.QUEUED, JobStatus.RUNNING):
                self.queue_rows[job.id] = card
            self.activity_list_layout.insertWidget(idx, card)

    def _empty_state_widget(self) -> QWidget:
        wrapper = QWidget()
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(24, 56, 24, 56)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if self._active_tab == "active":
            title_text = "Aktif indirme yok"
            hint_text = "Yeni bir bağlantı eklediğinizde ilerleme burada görünür."
        elif self._active_tab == "history":
            title_text = "Geçmiş kaydı yok"
            hint_text = "Tamamlanan indirmeler burada listelenir."
        else:
            title_text = "Henüz indirme yok"
            hint_text = "Başlamak için yukarıya bir bağlantı yapıştırın."

        title = QLabel(title_text)
        title.setObjectName("emptyStateTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hint = QLabel(hint_text)
        hint.setObjectName("emptyStateHint")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(hint)
        return wrapper

    def _clear_activity_layout(self) -> None:
        while self.activity_list_layout.count() > 1:
            item = self.activity_list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    # ------------------------------------------------------------------ #
    #  EVENT HANDLER'LAR
    # ------------------------------------------------------------------ #

    @Slot(str)
    def _on_url_changed(self, text: str) -> None:
        stripped = text.strip()
        platform = self._detect_platform(stripped) if stripped else ""
        self._update_platform_badge(platform)
        self.url_input.setToolTip(stripped)

        if not stripped:
            self.lbl_url_feedback.hide()
            self._set_ready(False)
            return

        if platform:
            self.lbl_url_feedback.hide()
            self._set_ready(True)
        else:
            self.lbl_url_feedback.setText("Geçerli bir URL yapıştırın.")
            self.lbl_url_feedback.show()
            self._set_ready(False)

    @Slot(str)
    def _on_format_changed(self, value: str) -> None:
        is_playlist = value == "playlist"
        self.btn_filename_toggle.setEnabled(not is_playlist)
        self.filename_input.setEnabled(not is_playlist)
        if is_playlist:
            self.filename_row.hide()
            self._set_filename_toggle_active(False)

    def _toggle_filename_row(self) -> None:
        show = not self.filename_row.isVisible()
        self.filename_row.setVisible(show)
        self._set_filename_toggle_active(show)
        if show:
            self.filename_input.setFocus()

    def _set_filename_toggle_active(self, active: bool) -> None:
        self.btn_filename_toggle.setProperty("active", active)
        self.btn_filename_toggle.style().unpolish(self.btn_filename_toggle)
        self.btn_filename_toggle.style().polish(self.btn_filename_toggle)

    def _folder_chip_label(self) -> str:
        return os.path.basename(os.path.normpath(self.download_dir)) or self.download_dir

    def _select_directory(self) -> None:
        new_dir = QFileDialog.getExistingDirectory(self, "İndirme Dizinini Seç", self.download_dir)
        if new_dir:
            self.download_dir = new_dir
            self.btn_folder_chip.setText(self._folder_chip_label())
            self.btn_folder_chip.setToolTip(self.download_dir)

    def _open_path(self, path: str) -> None:
        if path and os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _clear_history(self) -> None:
        self.controller.clear_history()

    # ------------------------------------------------------------------ #
    #  İNDİRME MANTIĞI
    # ------------------------------------------------------------------ #

    def _start_download(self) -> None:
        url = self.url_input.text().strip()
        if not url:
            return

        seg = self.format_segment.value()
        if seg == "playlist":
            mode = "video"
            is_playlist = True
        else:
            mode = seg
            is_playlist = False

        filename = (self.filename_input.text().strip() or None) if not is_playlist else None

        self.controller.enqueue_download(url, self.download_dir, mode, filename, is_playlist)
        self.url_input.clear()
        self._set_ready(False)

    # -- Yardımcılar --------------------------------------------------- #

    def _apply_status_color(self, error: bool) -> None:
        theme = THEMES[self._theme_name]
        color = theme["danger"] if error else theme["text_muted"]
        self.lbl_status_bar.setStyleSheet(
            f"background: transparent; font-size:12px; font-weight:600; color:{color};"
        )
        self._last_status_error = error

    def set_status(self, text: str, error: bool = False) -> None:
        avail = max(self.lbl_status_bar.width(), 160)
        key = (text, error, avail)
        if key == self._last_status_key:
            return
        self._last_status_key = key

        elided = QFontMetrics(self.lbl_status_bar.font()).elidedText(
            text, Qt.TextElideMode.ElideRight, avail
        )
        self.lbl_status_bar.setText(elided)
        self.lbl_status_bar.setToolTip(text if elided != text else "")
        if self._last_status_error is not error:
            self._apply_status_color(error)

    def _set_ready(self, ready: bool) -> None:
        self.btn_download.setEnabled(ready)
