"""
PyInstaller ile BaglantiIndirici.exe derler ("kararlı exe": her sürümde bayt bayt aynı çıktı).

Kararlı exe yalnızca sabit başlatıcıyı (`packaging/launcher.py`) içerir; uygulama kodu `_internal` altında `.pyc`
olarak durur (`--debug=noarchive`). `SOURCE_DATE_EPOCH` ve sabit sürüm kaynağı PE zaman damgasını/sürüm bilgisini
sabitler. Çıktının SHA-256 özeti `packaging/launcher.sha256` ile karşılaştırılır; farklıysa derleme DURUR.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_EXE_NAME = "BaglantiIndirici"
LAUNCHER_EPOCH = 1700000000  # DEĞİŞTİRME (bilerek yeni özet denemenin tek yolu)
HASH_FILE = ROOT / "packaging" / "launcher.sha256"

# QtWebSockets ve QtNetwork KESİNLİKLE dışlanmaz (Instagram CDP girişi bunları kullanır).
# yt_dlp de dışlanmaz: stdlib modüllerinin eksiksiz analizi için yedek olarak pakette kalır.
EXCLUDED_MODULES = (
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineQuick", "PySide6.QtWebEngineWidgets", "PySide6.QtWebChannel",
    "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DInput", "PySide6.Qt3DLogic",
    "PySide6.Qt3DAnimation", "PySide6.Qt3DExtras", "PySide6.QtQuick", "PySide6.QtQuick3D",
    "PySide6.QtQuickWidgets", "PySide6.QtQml", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtGraphs", "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtPdf",
    "PySide6.QtPdfWidgets", "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtLocation",
    "PySide6.QtPositioning", "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtSensors",
    "PySide6.QtSerialPort", "PySide6.QtSerialBus", "PySide6.QtTest", "PySide6.QtSql",
    "PySide6.QtTextToSpeech", "PySide6.QtRemoteObjects", "PySide6.QtSpatialAudio",
    "PySide6.QtVirtualKeyboard", "tkinter", "pytest",
)

# Kullanılmayan Qt DLL/klasörleri derleme sonrası `_internal/PySide6` altından silinir (exe özeti etkilenmez).
# Qt6WebSockets ve Qt6Network korunur!
UNUSED_QML_DIRS = (
    "Qt3D", "Qt5Compat", "QtCharts", "QtDataVisualization", "QtGraphs", "QtLocation", "QtMultimedia",
    "QtPositioning", "QtQuick3D", "QtRemoteObjects", "QtScxml", "QtSensors", "QtTest", "QtTextToSpeech",
    "QtWebChannel", "QtWebEngine", "QtWebView",
)
UNUSED_DLL_PREFIXES = (
    "Qt6WebEngine", "Qt6Pdf", "Qt63D", "Qt6Quick", "Qt6Qml", "Qt6Charts", "Qt6DataVisualization",
    "Qt6Graphs", "Qt6Location", "Qt6Multimedia", "Qt6Positioning", "Qt6RemoteObjects", "Qt6Scxml",
    "Qt6Sensors", "Qt6TextToSpeech", "Qt6WebChannel", "Qt6WebView", "Qt6SpatialAudio", "Qt6Test",
    "Qt6Designer", "Qt6Help", "Qt6Bluetooth", "Qt6Nfc", "Qt6SerialPort", "Qt6SerialBus", "Qt6Sql",
    "QtWebEngineProcess",
)
UNUSED_PACKAGE_DIRS = ("qml", "resources")


def executable_path() -> Path:
    return ROOT / "dist" / APP_EXE_NAME / f"{APP_EXE_NAME}.exe"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _find_ffmpeg_binary(root: Path) -> Path | None:
    min_real_bytes = 5_000_000
    local = root / "ffmpeg.exe"
    if local.is_file() and local.stat().st_size >= min_real_bytes:
        return local
    found = shutil.which("ffmpeg")
    if found:
        candidate = Path(found)
        if candidate.is_file() and candidate.stat().st_size >= min_real_bytes:
            return candidate
    return None


def pyinstaller_arguments(root: Path = ROOT) -> list[str]:
    """Özeti belirleyen bağımsız değişkenler (testle sabitlenir)."""
    sep = os.pathsep
    args = [
        str(root / "packaging" / "launcher.py"),
        f"--paths={root}",
        f"--name={APP_EXE_NAME}",
        "--onedir",
        "--windowed",
        "--clean",
        "--noconfirm",
        "--noupx",
        "--debug=noarchive",
        *(f"--exclude-module={module}" for module in EXCLUDED_MODULES),
        f"--icon={root / 'icons' / 'icon.ico'}",
        f"--version-file={root / 'packaging' / 'launcher_version_info.txt'}",
        f"--distpath={root / 'dist'}",
        f"--workpath={root / 'build'}",
        f"--specpath={root / 'build'}",
        f"--add-data={root / 'icons'}{sep}icons",
        f"--add-data={root / 'ui' / 'assets' / 'fonts'}{sep}ui/assets/fonts",
    ]
    ffmpeg = _find_ffmpeg_binary(root)
    if ffmpeg is not None:
        args.append(f"--add-binary={ffmpeg}{sep}.")
    return args


def is_unused(relative: str) -> bool:
    parts = relative.replace("\\", "/").split("/")
    if len(parts) < 2 or parts[0] != "PySide6":
        return False
    if parts[1] in UNUSED_PACKAGE_DIRS:
        return True
    if parts[1] == "qml":
        return len(parts) > 2 and parts[2] in UNUSED_QML_DIRS
    return len(parts) == 2 and parts[1].startswith(UNUSED_DLL_PREFIXES)


def prune(app_dir: Path) -> None:
    internal = app_dir / "_internal"
    package = internal / "PySide6"
    if not package.is_dir():
        return
    for path in list(package.iterdir()):
        if not is_unused(path.relative_to(internal).as_posix()):
            continue
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()


def copy_external_yt_dlp(app_dir: Path) -> Path | None:
    """Harici güncellenebilir yedek `lib/yt_dlp` klasörünü exe yanına kopyalar."""
    try:
        import yt_dlp
    except ImportError:
        print("UYARI: yt_dlp build ortamında bulunamadı; lib/yt_dlp kopyalanmadı.", file=sys.stderr)
        return None
    src = Path(yt_dlp.__file__).resolve().parent
    dest = app_dir / "lib" / "yt_dlp"
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dest)
    return dest


def check_launcher_hash(exe: Path, update: bool = False, hash_file: Path = HASH_FILE) -> None:
    """Derlenen exe özetini onaylanmışla karşılaştırır; farklıysa/dosya yoksa derlemeyi durdurur."""
    actual = sha256_of(exe)
    line = f"{actual} *{exe.name}\n"
    if update:
        hash_file.parent.mkdir(parents=True, exist_ok=True)
        hash_file.write_text(line, encoding="utf-8", newline="\n")
        print(f"[kapı] Onaylı exe özeti güncellendi: {actual}")
        return

    if not hash_file.is_file():
        print(
            "HATA: packaging/launcher.sha256 yok.\n"
            "  İlk kez derliyorsan: exe'yi bu makinede aç (build_verify.launch_check), sonra\n"
            "  `python build_installer.py --update-launcher-hash` ile özeti onayla.",
            file=sys.stderr,
        )
        sys.exit(1)

    approved = hash_file.read_text(encoding="utf-8").split()[0].lower()
    if approved != actual.lower():
        print(
            "HATA: Kararlı exe özeti DEĞİŞTİ; derleme ve yayın durduruldu.\n"
            f"  onaylanan: {approved}\n  derlenen : {actual}\n"
            "  Nedenleri: PyInstaller/Python sürümü, satır sonları, simge, sürüm kaynağı, giriş betiği.",
            file=sys.stderr,
        )
        sys.exit(1)
    print(f"[kapı] Kararlı exe özeti onaylananla aynı: {actual}")


def build_executable(update_hash: bool = False) -> Path:
    """PyInstaller'ı çalıştırır, Qt budaması + harici yt_dlp kopyası yapar, özet kapısından geçirir."""
    import PyInstaller.__main__

    os.environ["SOURCE_DATE_EPOCH"] = str(LAUNCHER_EPOCH)
    PyInstaller.__main__.run(pyinstaller_arguments())
    exe = executable_path()
    if not exe.is_file():
        print(f"HATA: exe oluşmadı: {exe}", file=sys.stderr)
        sys.exit(1)
    prune(exe.parent)
    copy_external_yt_dlp(exe.parent)
    check_launcher_hash(exe, update=update_hash)
    return exe


if __name__ == "__main__":
    build_executable(update_hash="--update-launcher-hash" in sys.argv)
