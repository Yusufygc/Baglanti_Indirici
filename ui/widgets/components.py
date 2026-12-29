from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton


class ModernCard(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("modernCard")


class HeaderLabel(QLabel):
    def __init__(self, text, subtitle=False):
        super().__init__(text)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName("headerSubtitle" if subtitle else "headerTitle")


class ModernButton(QPushButton):
    def __init__(self, text, btn_type="primary", handler=None, icon: QIcon | None = None):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)

        if btn_type == "primary":
            self.setObjectName("primaryButton")
            self.setFixedHeight(42)
            self.setMinimumWidth(96)
        elif btn_type == "danger":
            self.setObjectName("dangerButton")
            self.setFixedHeight(36)
            self.setMinimumWidth(80)
        elif btn_type == "secondary":
            self.setObjectName("secondaryButton")
            self.setFixedHeight(34)
        elif btn_type == "icon":
            self.setObjectName("iconButton")
            self.setFixedSize(32, 32)
        elif btn_type == "chip":
            self.setObjectName("toolbarChip")
            self.setFixedHeight(32)
        elif btn_type == "link":
            self.setObjectName("linkButton")

        if icon and not icon.isNull():
            self.setIcon(icon)
            self.setIconSize(QSize(15, 15))

        if handler:
            self.clicked.connect(handler)


class ModernInput(QLineEdit):
    def __init__(self, placeholder="", read_only=False):
        super().__init__()
        self.setPlaceholderText(placeholder)
        palette = self.palette()
        palette.setColor(QPalette.PlaceholderText, QColor("#8591A6"))
        self.setPalette(palette)
        if read_only:
            self.setReadOnly(True)
            self.setObjectName("pathDisplay")
        else:
            self.setObjectName("modernInput")


class SegmentControl(QFrame):
    """
    Segment control — birden fazla seçenekten birini vurgulayarak seçer.
    selectionChanged(str) sinyali seçim değişiminde tetiklenir.
    """
    selectionChanged = Signal(str)

    def __init__(self, options: list[tuple[str, str]], parent=None):
        """
        options: [(görünür_metin, değer), ...]
        """
        super().__init__(parent)
        self.setObjectName("segmentControl")
        self._buttons: dict[str, QPushButton] = {}
        self._current_value = ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        for text, value in options:
            btn = QPushButton(text)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFocusPolicy(Qt.TabFocus)
            btn.setProperty("active", False)
            btn.clicked.connect(lambda _, v=value: self.select(v))
            layout.addWidget(btn)
            self._buttons[value] = btn

        if options:
            self.select(options[0][1], emit=False)

    def select(self, value: str, emit: bool = True) -> None:
        if value == self._current_value:
            return
        for v, btn in self._buttons.items():
            active = (v == value)
            btn.setProperty("active", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._current_value = value
        if emit:
            self.selectionChanged.emit(value)

    def value(self) -> str:
        return self._current_value
