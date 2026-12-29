from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRect,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPalette, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from ui.assets.font_manager import FontManager
from ui.assets.icons import IconManager
from ui.themeing.style_sections import compact_bubble_styles
from ui.themeing.theme import LOG_COLORS, THEMES
from ui.widgets.components import ModernInput

_COLLAPSED_SIZE = 44
_ICON_PIXMAP_SIZE = 20
_EXPANDED_WIDTH = 380
_ACTION_SIZE = 28
_RIGHT_PAD = 6
_SCREEN_MARGIN = 24
_DRAG_THRESHOLD = 5
_ANIM_MS = 140
_FEEDBACK_MS = 1100
_SUCCESS_MS = 1600
_SUCCESS_COLOR = LOG_COLORS["success"]
_FAILURE_COLOR = LOG_COLORS["error"]


class CompactBubble(QWidget):
    """Tıkla-aç, her zaman üstte, kararlı mini pencere (hover aç/kapa yok).

    - Kısa tık: aç / kapat.
    - Basılı tutup sürükleme (>5px eşik): animasyonla çakışmadan taşır.
    - Açıkken: URL kutusu, Enter ile indirme, `⤢` ile ana pencereye dönüş,
      `✕` veya `Esc` ile daraltma.
    """

    url_submitted = Signal(str)
    restore_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("compactBubbleFrame")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFont(FontManager.application_font())

        self._theme_name = "dark"
        self._accent_color = QColor(THEMES["dark"]["accent"])
        self._text_color = QColor(THEMES["dark"]["text_button"])
        self._flash_color: QColor | None = None
        self._expanded = False
        self._icon_first = True

        self._press_global: QPoint | None = None
        self._press_win_pos: QPoint | None = None
        self._dragging = False
        self._last_pos: QPoint | None = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self._icon_label = QLabel(self)
        self._icon_label.setObjectName("compactBubbleIcon")
        self._icon_label.setFixedSize(_COLLAPSED_SIZE, _COLLAPSED_SIZE)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setPixmap(IconManager.app_icon().pixmap(_ICON_PIXMAP_SIZE, _ICON_PIXMAP_SIZE))
        self._icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self._url_input = ModernInput(placeholder="URL yapıştırın…")
        self._url_input.setObjectName("compactUrlInput")
        self._url_input.setVisible(False)
        self._url_input.returnPressed.connect(self._on_submit)

        self._btn_restore = QPushButton(self)
        self._btn_restore.setObjectName("compactActionButton")
        self._btn_restore.setFixedSize(_ACTION_SIZE, _ACTION_SIZE)
        self._btn_restore.setIconSize(QSize(14, 14))
        self._btn_restore.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_restore.setToolTip("Tam pencereye dön")
        self._btn_restore.setVisible(False)
        self._btn_restore.clicked.connect(self.restore_requested.emit)

        self._btn_collapse = QPushButton(self)
        self._btn_collapse.setObjectName("compactActionButton")
        self._btn_collapse.setFixedSize(_ACTION_SIZE, _ACTION_SIZE)
        self._btn_collapse.setIconSize(QSize(14, 14))
        self._btn_collapse.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_collapse.setToolTip("Daralt")
        self._btn_collapse.setVisible(False)
        self._btn_collapse.clicked.connect(self._collapse)

        self._right_spacer = QWidget(self)
        self._right_spacer.setFixedSize(_RIGHT_PAD, 1)
        self._right_spacer.setVisible(False)

        self._controls = (self._url_input, self._btn_restore, self._btn_collapse, self._right_spacer)
        self._rebuild_layout(icon_first=True)

        self.resize(_COLLAPSED_SIZE, _COLLAPSED_SIZE)

        self._anim = QPropertyAnimation(self, b"geometry")
        self._anim.setDuration(_ANIM_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._feedback_timer = QTimer(self)
        self._feedback_timer.setSingleShot(True)
        self._feedback_timer.timeout.connect(self._after_feedback)

        self._success_timer = QTimer(self)
        self._success_timer.setSingleShot(True)
        self._success_timer.timeout.connect(self._restore_icon)

        self.apply_theme(self._theme_name)

    # ---- tema ----
    def apply_theme(self, theme_name: str) -> None:
        self._theme_name = theme_name
        t = THEMES.get(theme_name, THEMES["dark"])
        self._accent_color = QColor(t["accent"])
        self._text_color = QColor(t["text_button"])
        self.setStyleSheet(compact_bubble_styles(t))
        self._btn_restore.setIcon(IconManager.get("expand", t["text_button"], 14))
        self._btn_collapse.setIcon(IconManager.get("close", t["text_button"], 14))
        muted = QColor(self._text_color)
        muted.setAlpha(175)
        palette = self._url_input.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, muted)
        palette.setColor(QPalette.ColorRole.Text, self._text_color)
        self._url_input.setPalette(palette)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(self._flash_color or self._accent_color)
        painter.setPen(QPen(QColor(255, 255, 255, 42), 1))
        rect = self.rect().adjusted(0, 0, -1, -1)
        radius = rect.height() / 2
        painter.drawRoundedRect(rect, radius, radius)
        super().paintEvent(event)

    # ---- gösterim ----
    def show_at_last_position(self) -> None:
        if self._last_pos is None:
            screen = QGuiApplication.primaryScreen()
            avail = screen.availableGeometry()
            x = avail.right() - _COLLAPSED_SIZE - _SCREEN_MARGIN
            y = avail.bottom() - _COLLAPSED_SIZE - _SCREEN_MARGIN
            self._last_pos = QPoint(x, y)
        self._anim.stop()
        self._expanded = False
        self._set_controls_visible(False)
        self._url_input.clear()
        self._rebuild_layout(icon_first=True)
        self.setGeometry(self._last_pos.x(), self._last_pos.y(), _COLLAPSED_SIZE, _COLLAPSED_SIZE)
        self.show()
        self.raise_()

    def hideEvent(self, event) -> None:
        self._anim.stop()
        self._last_pos = self._icon_global_pos()
        super().hideEvent(event)

    # ---- konum & düzen ----
    def _icon_global_pos(self) -> QPoint:
        return self.mapToGlobal(self._icon_label.pos())

    def _set_controls_visible(self, visible: bool) -> None:
        for widget in self._controls:
            widget.setVisible(visible)

    def _rebuild_layout(self, icon_first: bool) -> None:
        layout = self.layout()
        while layout.count():
            layout.takeAt(0)
        self._icon_first = icon_first
        if icon_first:
            layout.addWidget(self._icon_label)
            layout.addWidget(self._url_input, 1)
            layout.addWidget(self._btn_restore)
            layout.addWidget(self._btn_collapse)
            layout.addWidget(self._right_spacer)
        else:
            layout.addWidget(self._right_spacer)
            layout.addWidget(self._btn_restore)
            layout.addWidget(self._btn_collapse)
            layout.addWidget(self._url_input, 1)
            layout.addWidget(self._icon_label)

    # ---- aç / kapat (yalnızca tıklama ve Esc/✕ ile) ----
    def _expand(self) -> None:
        if self._expanded:
            return
        self._expanded = True
        anchor = self._icon_global_pos()
        self._set_controls_visible(True)

        screen = QGuiApplication.screenAt(anchor) or QGuiApplication.primaryScreen()
        avail = screen.availableGeometry()
        if anchor.x() + _EXPANDED_WIDTH > avail.right():
            self._rebuild_layout(icon_first=False)
            new_x = anchor.x() - (_EXPANDED_WIDTH - _COLLAPSED_SIZE)
        else:
            self._rebuild_layout(icon_first=True)
            new_x = anchor.x()

        target = QRect(new_x, anchor.y(), _EXPANDED_WIDTH, _COLLAPSED_SIZE)
        self._animate_to(target)
        self.raise_()
        self.activateWindow()
        self._url_input.setFocus(Qt.FocusReason.PopupFocusReason)

    def _collapse(self) -> None:
        if not self._expanded:
            return
        self._expanded = False
        anchor = self._icon_global_pos()
        self._set_controls_visible(False)
        self._url_input.setReadOnly(False)
        self._url_input.clear()
        self._rebuild_layout(icon_first=True)
        target = QRect(anchor.x(), anchor.y(), _COLLAPSED_SIZE, _COLLAPSED_SIZE)
        self._animate_to(target)

    def _animate_to(self, rect: QRect) -> None:
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(rect)
        self._anim.start()

    # ---- tıkla vs sürükle ----
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._anim.stop()
            self._press_global = event.globalPosition().toPoint()
            self._press_win_pos = self.pos()
            self._dragging = False
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if (
            self._press_global is not None
            and self._press_win_pos is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            delta = event.globalPosition().toPoint() - self._press_global
            if not self._dragging and delta.manhattanLength() >= _DRAG_THRESHOLD:
                self._dragging = True
            if self._dragging:
                self.move(self._press_win_pos + delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press_global is not None:
            was_dragging = self._dragging
            self._press_global = None
            self._press_win_pos = None
            self._dragging = False
            if not was_dragging and self._icon_label.geometry().contains(event.position().toPoint()):
                if self._expanded:
                    self._collapse()
                else:
                    self._expand()
            elif was_dragging:
                self._last_pos = self._icon_global_pos()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape and self._expanded:
            self._collapse()
            event.accept()
            return
        super().keyPressEvent(event)

    # ---- indirme sonucu geri bildirimi ----
    def flash_result(self, success: bool) -> None:
        self._flash_color = QColor(_SUCCESS_COLOR if success else _FAILURE_COLOR)
        self.update()
        self._icon_label.setText("")
        self._icon_label.setStyleSheet("background: transparent;")
        self._icon_label.setPixmap(
            IconManager.pixmap("check" if success else "close", "#FFFFFF", 18)
        )
        self._success_timer.start(_SUCCESS_MS)

    def _restore_icon(self) -> None:
        self._flash_color = None
        self.update()
        self._icon_label.setText("")
        self._icon_label.setStyleSheet("background: transparent;")
        self._icon_label.setPixmap(IconManager.app_icon().pixmap(_ICON_PIXMAP_SIZE, _ICON_PIXMAP_SIZE))

    # ---- url gönderimi ----
    def _on_submit(self) -> None:
        url = self._url_input.text().strip()
        if not url:
            return
        self.url_submitted.emit(url)
        self._show_feedback("Kuyruğa eklendi")

    def _show_feedback(self, text: str) -> None:
        self._url_input.setReadOnly(True)
        self._url_input.setText(text)
        self._feedback_timer.start(_FEEDBACK_MS)

    def _after_feedback(self) -> None:
        self._url_input.setReadOnly(False)
        self._url_input.clear()
        if self._expanded:
            self._url_input.setFocus()
