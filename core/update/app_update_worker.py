from PySide6.QtCore import QObject, QThread, Signal

from core.logger import get_logger

from .app_update_service import (
    AppUpdateError,
    UpdateInfo,
    check_for_new_version,
    download_installer,
)

logger = get_logger("app_update_worker")


class AppUpdateCheckSignals(QObject):
    update_found = Signal(object)  # UpdateInfo
    up_to_date = Signal()
    error = Signal(str)


class AppUpdateCheckWorker(QThread):
    def __init__(self, ignore_skipped: bool = False):
        super().__init__()
        self.ignore_skipped = ignore_skipped
        self.signals = AppUpdateCheckSignals()

    def run(self):
        try:
            info = check_for_new_version(ignore_skipped=self.ignore_skipped)
            if info is not None:
                self.signals.update_found.emit(info)
            else:
                self.signals.up_to_date.emit()
        except AppUpdateError as exc:
            logger.debug("Uygulama güncelleme denetimi başarısız: %s", exc)
            self.signals.error.emit(str(exc))
        except Exception as exc:
            logger.exception("Uygulama güncelleme denetiminde beklenmeyen hata")
            self.signals.error.emit(str(exc))


class AppUpdateDownloadSignals(QObject):
    progress = Signal(int)
    completed = Signal(str)  # Path str
    error = Signal(str)


class AppUpdateDownloadWorker(QThread):
    def __init__(self, info: UpdateInfo):
        super().__init__()
        self.info = info
        self.signals = AppUpdateDownloadSignals()

    def run(self):
        try:
            def _progress(received: int, total: int) -> None:
                if total > 0:
                    self.signals.progress.emit(min(100, int(received * 100 / total)))

            target = download_installer(self.info, progress=_progress)
            self.signals.completed.emit(str(target))
        except AppUpdateError as exc:
            self.signals.error.emit(str(exc))
        except Exception as exc:
            logger.exception("Uygulama güncellemesi indirilirken beklenmeyen hata")
            self.signals.error.emit(str(exc))
