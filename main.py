import sys


def _register_external_yt_dlp():
    """
    yt_dlp'yi exe icine gomulu olmaktan cikarip harici, guncellenebilir
    lib/yt_dlp klasorunden yuklemek icin sys.path'i ayarlar.
    Diger TUM proje importlarindan ONCE calismalidir.
    """
    from core.config import get_yt_dlp_lib_dir
    lib_dir = get_yt_dlp_lib_dir()
    if lib_dir and lib_dir not in sys.path:
        sys.path.insert(0, lib_dir)


_register_external_yt_dlp()

from core.logger import enable_native_crash_dump, get_logger, install_excepthook

install_excepthook()
enable_native_crash_dump()

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from core.update.app_update_service import cleanup_update_dir, update_check_allowed
from ui.assets.font_manager import FontManager
from ui.window.main_window import MainWindow


def _schedule_app_update_check(app: QApplication, window: MainWindow) -> None:
    if not update_check_allowed():
        return

    from core.update.app_update_worker import AppUpdateCheckWorker
    from ui.window.update_dialog import AppUpdateDialog

    timer = QTimer(window)
    timer.setSingleShot(True)
    timer.setInterval(3000)

    def _start() -> None:
        worker = AppUpdateCheckWorker()
        # QTimer tek seferlik calistiktan sonra closure GC edilir; referans window'da kalmali.
        window._app_update_worker = worker

        def _on_found(info) -> None:
            dialog = AppUpdateDialog(info, parent=window)
            dialog.quit_requested.connect(app.quit)
            dialog.exec()

        def _on_finished() -> None:
            if window._app_update_worker is worker:
                window._app_update_worker = None

        worker.signals.update_found.connect(_on_found)
        worker.finished.connect(_on_finished)
        worker.start()

    window._app_update_timer = timer
    timer.timeout.connect(_start)
    timer.start()


def main():
    """
    Uygulama giriş noktası.
    """
    logger = get_logger("app")
    logger.info("Uygulama basladi")
    cleanup_update_dir()

    app = QApplication(sys.argv)
    FontManager.load_fonts()
    app.setFont(FontManager.application_font())

    # Ana pencereyi oluştur ve göster
    window = MainWindow()
    window.show()
    _schedule_app_update_check(app, window)

    exit_code = app.exec()
    logger.info("Uygulama kapandi (exit_code=%s)", exit_code)
    sys.exit(exit_code)

if __name__ == '__main__':
    main()
