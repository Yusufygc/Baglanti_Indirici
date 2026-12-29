import logging
import os
import shutil
import tempfile

_TEST_HOME = tempfile.mkdtemp(prefix="baglantiindirici_test_home_")
os.environ.setdefault("BAGLANTIINDIRICI_HOME", _TEST_HOME)
os.environ.setdefault("BAGLANTIINDIRICI_NO_UPDATE_CHECK", "1")


def pytest_sessionfinish(session, exitstatus):
    root_logger = logging.getLogger("baglanti_indirici")
    for handler in list(root_logger.handlers):
        try:
            handler.close()
        except OSError:
            pass
        root_logger.removeHandler(handler)

    try:
        import core.logger as logger_mod

        if getattr(logger_mod, "_native_crash_file", None) is not None:
            try:
                logger_mod._native_crash_file.close()
            except OSError:
                pass
            logger_mod._native_crash_file = None
        logger_mod._configured = False
    except (ImportError, OSError):
        pass

    shutil.rmtree(_TEST_HOME, ignore_errors=True)
