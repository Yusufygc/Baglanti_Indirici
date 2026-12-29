"""
Tek komutla yayın dosyaları: exe (kapıdan geçer) -> exe denemesi -> Inno kurulum dosyası -> .sha256 -> eski temizliği -> kurulum denemesi.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import build_exe
import build_verify
from version import APP_NAME, __version__

ROOT = Path(__file__).resolve().parent
ISS_FILE = ROOT / "packaging" / "BaglantiIndirici.iss"
INSTALLER_DIR = ROOT / "dist" / "installer"
GROUP_NAME = "Baglanti Indirici"


def find_iscc() -> str | None:
    found = shutil.which("ISCC") or shutil.which("iscc")
    if found:
        return found
    candidates = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def installer_path(version: str = __version__) -> Path:
    return INSTALLER_DIR / f"{APP_NAME}-Setup-{version}.exe"


def write_checksum(installer: Path) -> Path:
    checksum = build_exe.sha256_of(installer)
    target = installer.with_name(installer.name + ".sha256")
    target.write_text(f"{checksum} *{installer.name}\n", encoding="utf-8", newline="\n")
    return target


def prune_old_installers(keep: Path) -> list[Path]:
    keep_names = {keep.name, keep.name + ".sha256"}
    removed: list[Path] = []
    if not keep.parent.is_dir():
        return removed
    for entry in keep.parent.glob(f"{APP_NAME}-Setup-*.exe*"):
        if entry.name not in keep_names and entry.is_file():
            entry.unlink()
            removed.append(entry)
    return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bağlantı İndirici kurulum dosyasını üretir")
    parser.add_argument("--skip-build", action="store_true")
    parser.add_argument("--no-verify", action="store_true")
    parser.add_argument("--update-launcher-hash", action="store_true")
    args = parser.parse_args(argv)

    verify = not args.no_verify and not os.environ.get("CI")
    iscc = find_iscc()
    if iscc is None:
        print("HATA: Inno Setup 6 (ISCC.exe) bulunamadı. Kur: choco install innosetup -y", file=sys.stderr)
        return 1

    if args.skip_build:
        exe = build_exe.executable_path()
        if not exe.is_file():
            print(f"HATA: {exe} yok; --skip-build için önce derle.", file=sys.stderr)
            return 1
    else:
        exe = build_exe.build_executable(update_hash=args.update_launcher_hash)

    if verify:
        result = build_verify.launch_check(exe)
        print(f"[deneme] exe: {'BAŞARILI' if result.ok else 'BAŞARISIZ'} - {result.detail}")
        if not result.ok:
            print("HATA: Derlenen exe bu makinede açılmadı.", file=sys.stderr)
            return 1

    INSTALLER_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run([iscc, f"/DAppVersion={__version__}", str(ISS_FILE)], check=True)
    installer = installer_path()
    if not installer.is_file():
        print(f"HATA: kurulum dosyası oluşmadı: {installer}", file=sys.stderr)
        return 1
    checksum_file = write_checksum(installer)
    removed = prune_old_installers(installer)
    if removed:
        print(f"[temizlik] {len(removed)} eski kurulum dosyası silindi.")
    print(f"[yayın] {installer.name} ({installer.stat().st_size / 1_048_576:.1f} MB), özet: {checksum_file.name}")

    if verify:
        result = build_verify.installer_check(installer, ISS_FILE, GROUP_NAME, f"{build_exe.APP_EXE_NAME}.exe")
        label = "BAŞARILI" if result.ok else "UYARI"
        print(f"[deneme] kurulum dosyası: {label} - {result.detail}")
        if not result.ok:
            print(
                "UYARI: Kurulum dosyası bu makinede denenemedi; Release'e yüklemeden önce elle aç.",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
