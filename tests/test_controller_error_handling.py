from core.domain import DownloadJob, DownloadOptions, JobStatus
from core.instagram import session as ig_session
from ui.window.controller import MainWindowController


class _FakeView:
    def __init__(self):
        self.status_messages = []
        self.queue_jobs = []
        self.history_renders = []
        self.compact_flashes = []
        self.ig_prompts = []

    def upsert_queue_job(self, job):
        self.queue_jobs.append(job)

    def set_status(self, text, error=False):
        self.status_messages.append((text, error))

    def render_history(self, jobs):
        self.history_renders.append(jobs)

    def render_queue(self, jobs):
        self.queue_jobs.extend(jobs)

    def flash_compact_result(self, success):
        self.compact_flashes.append(success)

    def prompt_instagram_login(self, message):
        self.ig_prompts.append(message)


class _RaisingQueueService:
    def enqueue(self, url, options):
        raise ValueError("gecersiz IPv6 URL")


class _FakeHistoryRepository:
    def list_recent(self, limit=30):
        return []


def _make_job(status: JobStatus, error_message: str | None = None) -> DownloadJob:
    return DownloadJob(
        url="https://example.com/v",
        normalized_url="https://example.com/v",
        platform="Web",
        options=DownloadOptions(download_dir="/tmp"),
        status=status,
        error_message=error_message,
    )


def test_enqueue_download_handles_malformed_url_without_crashing():
    view = _FakeView()
    controller = MainWindowController(
        view,
        history_repository=_FakeHistoryRepository(),
        queue_service=_RaisingQueueService(),
    )

    result = controller.enqueue_download("http://[bozuk", "/tmp", "video", None, False)

    assert result is None
    assert view.queue_jobs == []
    assert view.status_messages
    text, is_error = view.status_messages[-1]
    assert is_error is True
    assert "Gecersiz baglanti" in text


def test_on_job_updated_completed_flashes_success():
    view = _FakeView()
    controller = MainWindowController(view, history_repository=_FakeHistoryRepository())

    controller._on_job_updated(_make_job(JobStatus.COMPLETED))

    assert view.compact_flashes == [True]
    assert view.status_messages[-1] == ("Indirme tamamlandi.", False)


def test_on_job_updated_failed_regular_error_flashes_failure():
    view = _FakeView()
    controller = MainWindowController(view, history_repository=_FakeHistoryRepository())

    controller._on_job_updated(_make_job(JobStatus.FAILED, "Indirme hatasi: 404"))

    assert view.compact_flashes == [False]
    assert view.ig_prompts == []
    assert view.status_messages[-1] == ("Indirme hatasi: 404", True)


def test_on_job_updated_failed_instagram_login_clears_expired_session(monkeypatch):
    cleared = []
    monkeypatch.setattr(ig_session, "has_session", lambda: True)
    monkeypatch.setattr(ig_session, "clear_session", lambda: cleared.append(True))

    view = _FakeView()
    controller = MainWindowController(view, history_repository=_FakeHistoryRepository())

    controller._on_job_updated(
        _make_job(JobStatus.FAILED, f"Indirme hatasi: {ig_session.INSTAGRAM_LOGIN_REQUIRED_MSG}")
    )

    assert cleared == [True]
    assert len(view.ig_prompts) == 1
    assert "suresi dolmus" in view.ig_prompts[0]
    assert view.compact_flashes == [False]


def test_on_job_updated_failed_instagram_login_without_session_does_not_clear(monkeypatch):
    cleared = []
    monkeypatch.setattr(ig_session, "has_session", lambda: False)
    monkeypatch.setattr(ig_session, "clear_session", lambda: cleared.append(True))

    view = _FakeView()
    controller = MainWindowController(view, history_repository=_FakeHistoryRepository())

    controller._on_job_updated(
        _make_job(JobStatus.FAILED, f"Indirme hatasi: {ig_session.INSTAGRAM_LOGIN_REQUIRED_MSG}")
    )

    assert cleared == []
    assert len(view.ig_prompts) == 1
    assert view.compact_flashes == [False]


def test_on_job_updated_skips_history_render_when_hidden():
    view = _FakeView()
    view.is_history_visible = lambda: False
    controller = MainWindowController(view, history_repository=_FakeHistoryRepository())

    controller._on_job_updated(_make_job(JobStatus.COMPLETED))
    controller._on_queue_idle()

    assert view.history_renders == []


def test_on_job_updated_renders_history_only_for_completed_when_visible():
    view = _FakeView()
    view.is_history_visible = lambda: True
    controller = MainWindowController(view, history_repository=_FakeHistoryRepository())

    controller._on_job_updated(_make_job(JobStatus.FAILED, "hata"))
    controller._on_job_updated(_make_job(JobStatus.CANCELLED))
    assert view.history_renders == []

    controller._on_job_updated(_make_job(JobStatus.COMPLETED))
    assert len(view.history_renders) == 1
