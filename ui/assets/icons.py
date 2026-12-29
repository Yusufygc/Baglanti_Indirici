import os
import sys
from pathlib import Path
from typing import ClassVar

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication, QStyle


class IconManager:
    """Merkezi vektör SVG ikon yöneticisi (2x HiDPI + dinamik currentColor).

    Hem geliştirme ortamında hem PyInstaller paketinde doğru yolu çözer.
    """

    _icon_cache: ClassVar[dict[tuple[str, str | None, int], QIcon]] = {}
    _pixmap_cache: ClassVar[dict[tuple[str, str | None, int], QPixmap]] = {}
    _svg_cache: ClassVar[dict[str, str]] = {}
    _base_dir: ClassVar[str | None] = None

    @classmethod
    def _get_base_dir(cls) -> str:
        if cls._base_dir is None:
            if hasattr(sys, "_MEIPASS"):
                cls._base_dir = sys._MEIPASS
            else:
                current_path = Path(__file__).resolve()
                for parent in current_path.parents:
                    if (parent / "icons" / "icon.ico").exists():
                        cls._base_dir = str(parent)
                        break
                else:
                    cls._base_dir = str(current_path.parents[2])
        return cls._base_dir

    @classmethod
    def resource_path(cls, relative_path: str) -> str:
        return os.path.join(cls._get_base_dir(), relative_path)

    @classmethod
    def app_icon(cls) -> QIcon:
        path = cls.resource_path("icons/icon.ico")
        if os.path.exists(path):
            return QIcon(path)
        return QIcon()

    @classmethod
    def pixmap(cls, name: str, color: str | None = None, size: int = 16) -> QPixmap:
        key = (name, color, size)
        cached = cls._pixmap_cache.get(key)
        if cached is not None:
            return cached

        svg_path = cls.resource_path(f"icons/{name}.svg")
        if os.path.isfile(svg_path):
            raw = cls._read_svg(svg_path)
            if color:
                raw = raw.replace("currentColor", color)
            rendered = cls._render_svg_pixmap(raw, size)
            cls._pixmap_cache[key] = rendered
            return rendered

        icon = cls._load_fallback_file(name)
        if icon.isNull():
            icon = cls._load_builtin(name)
        pm = icon.pixmap(size, size) if not icon.isNull() else QPixmap()
        cls._pixmap_cache[key] = pm
        return pm

    @classmethod
    def get(cls, name: str, color: str | None = None, size: int = 16) -> QIcon:
        key = (name, color, size)
        cached = cls._icon_cache.get(key)
        if cached is not None:
            return cached

        svg_path = cls.resource_path(f"icons/{name}.svg")
        if os.path.isfile(svg_path):
            icon = QIcon(cls.pixmap(name, color=color, size=size))
        else:
            icon = cls._load_fallback_file(name)
            if icon.isNull():
                icon = cls._load_builtin(name)

        cls._icon_cache[key] = icon
        return icon

    @classmethod
    def _read_svg(cls, path: str) -> str:
        cached = cls._svg_cache.get(path)
        if cached is None:
            with open(path, encoding="utf-8") as handle:
                cached = handle.read()
            cls._svg_cache[path] = cached
        return cached

    @staticmethod
    def _render_svg_pixmap(svg_text: str, size: int) -> QPixmap:
        dpr = 2.0
        px = max(1, round(size * dpr))
        pixmap = QPixmap(px, px)
        pixmap.fill(Qt.GlobalColor.transparent)

        renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        renderer.render(painter, QRectF(0, 0, px, px))
        painter.end()
        pixmap.setDevicePixelRatio(dpr)
        return pixmap

    @classmethod
    def _load_fallback_file(cls, name: str) -> QIcon:
        for ext in ("png", "ico"):
            path = cls.resource_path(f"icons/{name}.{ext}")
            if os.path.exists(path):
                return QIcon(path)
        return QIcon()

    @classmethod
    def _load_builtin(cls, name: str) -> QIcon:
        style = QApplication.style()
        mapping = {
            "folder": QStyle.StandardPixmap.SP_DirIcon,
            "folder_open": QStyle.StandardPixmap.SP_DirOpenIcon,
            "download": QStyle.StandardPixmap.SP_ArrowDown,
            "cancel": QStyle.StandardPixmap.SP_DialogCancelButton,
            "file": QStyle.StandardPixmap.SP_FileIcon,
        }
        if name in mapping:
            return style.standardIcon(mapping[name])
        return QIcon()

    @classmethod
    def clear_cache(cls) -> None:
        cls._icon_cache.clear()
        cls._pixmap_cache.clear()
        cls._svg_cache.clear()
