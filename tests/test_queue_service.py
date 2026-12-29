from core.domain import DownloadOptions, JobStatus
from core.history import HistoryRepository
from core.queue import DownloadQueueService


def test_queue_service_runs_jobs_fifo(tmp_path):
    queue = DownloadQueueService(HistoryRepository(str(tmp_path / "history.sqlite3")))
    options = DownloadOptions(download_dir=str(tmp_path))

    first = queue.enqueue("https://example.com/1", options)
    second = queue.enqueue("https://example.com/2", options)

    assert queue.next_job().id == first.id
    queue.mark_completed(first.id, str(tmp_path))
    assert queue.next_job().id == second.id


def test_queue_service_cancels_queued_job(tmp_path):
    queue = DownloadQueueService(HistoryRepository(str(tmp_path / "history.sqlite3")))
    job = queue.enqueue("https://example.com/1", DownloadOptions(download_dir=str(tmp_path)))

    cancelled = queue.cancel(job.id)

    assert cancelled.status == JobStatus.CANCELLED
    assert queue.next_job() is None


def test_queue_service_cancel_purges_remnant(tmp_path):
    repo = HistoryRepository(str(tmp_path / "history.sqlite3"))
    queue = DownloadQueueService(repo)
    job = queue.enqueue("https://example.com/1", DownloadOptions(download_dir=str(tmp_path)))

    queue.cancel(job.id)

    # Kalinti kalmamali: ne bellekte ne gecmis DB'sinde iz olmali.
    assert job.id not in {j.id for j in queue.list_jobs()}
    assert repo.get(job.id) is None


def test_queue_service_retries_from_history(tmp_path):
    repo = HistoryRepository(str(tmp_path / "history.sqlite3"))
    queue = DownloadQueueService(repo)
    job = queue.enqueue("https://example.com/1", DownloadOptions(download_dir=str(tmp_path)))
    queue.mark_failed(job.id, "failed")

    retried = queue.retry(job.id)

    assert retried.id != job.id
    assert retried.status == JobStatus.QUEUED
    assert queue.next_job().id == retried.id


def test_queue_service_skips_persist_on_progress_and_persists_on_complete(tmp_path):
    class _CountingRepo:
        def __init__(self):
            self.writes = 0
            self.items = {}

        def add_or_update(self, job):
            self.writes += 1
            self.items[job.id] = job

        def delete(self, job_id):
            self.items.pop(job_id, None)

    repo = _CountingRepo()
    queue = DownloadQueueService(repo)
    job = queue.enqueue("https://example.com/1", DownloadOptions(download_dir=str(tmp_path)))
    queue.next_job()
    writes_before_progress = repo.writes

    queue.mark_progress(job.id, 10, "Indiriliyor")
    queue.mark_progress(job.id, 50, "Indiriliyor")
    queue.mark_message(job.id, "Isleniyor")
    assert repo.writes == writes_before_progress

    queue.mark_completed(job.id, str(tmp_path))
    assert repo.writes == writes_before_progress + 1


def test_queue_service_prunes_finished_jobs_from_memory_while_retry_works(tmp_path):
    repo = HistoryRepository(str(tmp_path / "history.sqlite3"))
    queue = DownloadQueueService(repo)
    options = DownloadOptions(download_dir=str(tmp_path))

    first = queue.enqueue("https://example.com/1", options)
    queue.next_job()
    queue.mark_completed(first.id, str(tmp_path))
    assert queue.list_jobs() == []

    second = queue.enqueue("https://example.com/2", options)
    queue.next_job()
    queue.mark_failed(second.id, "boom")
    assert queue.list_jobs() == []

    retried = queue.retry(second.id)
    assert retried is not None
    assert retried.id != second.id
    assert retried.status == JobStatus.QUEUED
