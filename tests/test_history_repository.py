import json
import sqlite3
from contextlib import closing

from core.domain import DownloadJob, DownloadOptions, JobStatus
from core.history import HistoryRepository


def test_history_repository_persists_and_lists_jobs(tmp_path):
    repo = HistoryRepository(str(tmp_path / "history.sqlite3"))
    job = DownloadJob(
        url="https://example.com/video",
        normalized_url="https://example.com/video",
        platform="Web",
        options=DownloadOptions(download_dir=str(tmp_path)),
    )

    repo.add_or_update(job)
    updated = job.update(status=JobStatus.COMPLETED, progress_percent=100)
    repo.add_or_update(updated)

    assert repo.get(job.id).status == JobStatus.COMPLETED
    assert repo.list_recent()[0].id == job.id


def test_list_recent_only_returns_completed(tmp_path):
    repo = HistoryRepository(str(tmp_path / "history.sqlite3"))
    base = DownloadJob(
        url="https://example.com/video",
        normalized_url="https://example.com/video",
        platform="Web",
        options=DownloadOptions(download_dir=str(tmp_path)),
    )
    repo.add_or_update(base.update(status=JobStatus.FAILED))
    repo.add_or_update(base.update(status=JobStatus.CANCELLED))

    assert repo.list_recent() == []

    repo.add_or_update(base.update(status=JobStatus.COMPLETED))
    recent = repo.list_recent()
    assert len(recent) == 1
    assert recent[0].status == JobStatus.COMPLETED


def test_delete_removes_single_row(tmp_path):
    repo = HistoryRepository(str(tmp_path / "history.sqlite3"))
    job = DownloadJob(
        url="https://example.com/video",
        normalized_url="https://example.com/video",
        platform="Web",
        options=DownloadOptions(download_dir=str(tmp_path)),
    )
    repo.add_or_update(job)

    repo.delete(job.id)

    assert repo.get(job.id) is None


def test_history_repository_clear_removes_rows(tmp_path):
    repo = HistoryRepository(str(tmp_path / "history.sqlite3"))
    repo.add_or_update(DownloadJob(
        url="https://example.com/video",
        normalized_url="https://example.com/video",
        platform="Web",
        options=DownloadOptions(download_dir=str(tmp_path)),
    ))

    repo.clear()

    assert repo.list_recent() == []


def test_history_repository_ignores_legacy_option_fields(tmp_path):
    db_path = str(tmp_path / "history.sqlite3")
    repo = HistoryRepository(db_path)
    legacy_options = json.dumps({
        "download_dir": str(tmp_path),
        "mode": "video",
        "filename": "eski",
        "is_playlist": False,
        "quality": "best",
        "audio_bitrate": "192",
        "subtitles": False,
    })
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute(
            """
                INSERT INTO download_history (
                    id, url, normalized_url, platform, options_json, status,
                    created_at, finished_at, progress_percent, status_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
            (
                "legacy-1",
                "https://example.com/v",
                "https://example.com/v",
                "Web",
                legacy_options,
                JobStatus.COMPLETED.value,
                "2026-01-01T00:00:00+00:00",
                "2026-01-01T00:01:00+00:00",
                100,
                "Tamamlandi",
            ),
        )

    recent = repo.list_recent()
    assert len(recent) == 1
    assert recent[0].options.filename == "eski"


def test_history_repository_creates_status_finished_index(tmp_path):
    db_path = str(tmp_path / "history.sqlite3")
    HistoryRepository(db_path)

    with closing(sqlite3.connect(db_path)) as conn:
        index_names = {row[1] for row in conn.execute("PRAGMA index_list(download_history)").fetchall()}

    assert "idx_history_status_finished" in index_names
