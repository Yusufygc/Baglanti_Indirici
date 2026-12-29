from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICONS_DIR = ROOT / "icons"
EXPECTED_ICONS = (
    "folder",
    "folder_open",
    "download",
    "cancel",
    "sun",
    "moon",
    "compact",
    "expand",
    "close",
    "retry",
    "edit",
    "check",
    "instagram",
)


def test_all_svg_icons_exist_and_use_current_color():
    for name in EXPECTED_ICONS:
        svg_path = ICONS_DIR / f"{name}.svg"
        assert svg_path.is_file(), f"Eksik ikon: {svg_path}"
        content = svg_path.read_text(encoding="utf-8")
        assert "currentColor" in content, f"{svg_path.name} currentColor kullanmiyor"


def test_rendered_svg_icons_fill_all_four_quadrants():
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from ui.assets.icons import IconManager

    _app = QApplication.instance() or QApplication([])
    IconManager.clear_cache()

    for name in ("sun", "instagram", "folder", "close", "retry"):
        img = IconManager.pixmap(name, "#22C55E", 16).toImage()
        w, h = img.width(), img.height()
        assert w == 32 and h == 32
        mx, my = w // 2, h // 2
        quadrants = [
            (0, mx, 0, my),
            (mx, w, 0, my),
            (0, mx, my, h),
            (mx, w, my, h),
        ]
        for x0, x1, y0, y1 in quadrants:
            has_ink = any(img.pixelColor(x, y).alpha() > 0 for x in range(x0, x1) for y in range(y0, y1))
            assert has_ink, f"{name} ikonu kirpik: ceyrek ({x0}:{x1}, {y0}:{y1}) bos"
