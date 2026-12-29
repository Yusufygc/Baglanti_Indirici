import hashlib
from contextlib import contextmanager

import pytest

from core.update import app_update_service as svc

REPO = "Yusufygc/Baglanti_Indirici"


def _make_release(
    tag="v1.1.0",
    name="BaglantiIndirici-Setup-1.1.0.exe",
    size=10,
    digest="sha256:" + "a" * 64,
    draft=False,
    prerelease=False,
    sha_asset=False,
):
    assets = [
        {
            "name": name,
            "size": size,
            "browser_download_url": f"https://github.com/{REPO}/releases/download/{tag}/{name}",
            "digest": digest,
        }
    ]
    if sha_asset:
        assets.append({
            "name": f"{name}.sha256",
            "browser_download_url": f"https://github.com/{REPO}/releases/download/{tag}/{name}.sha256",
        })
    return {
        "tag_name": tag,
        "draft": draft,
        "prerelease": prerelease,
        "assets": assets,
        "body": "Yenilikler",
    }


class _FakeResp:
    def __init__(self, payload: bytes):
        self._data = payload
        self._pos = 0

    def read(self, n=-1):
        if n < 0:
            out = self._data[self._pos:]
            self._pos = len(self._data)
            return out
        out = self._data[self._pos:self._pos + n]
        self._pos += len(out)
        return out


def _opener_for(mapping: dict[str, bytes]):
    @contextmanager
    def _open(request):
        yield _FakeResp(mapping[request.full_url])

    return _open


def test_parse_and_compare_versions_numerically():
    assert svc.parse_version("v2.10.0") == (2, 10, 0)
    assert svc.parse_version("2.2.0-rc1") is None
    assert svc.is_newer("2.10.0", "2.9.0") is True
    assert svc.is_newer("1.0.0", "1.0.0") is False


def test_release_to_update_filters_draft_prerelease_and_older():
    assert svc.release_to_update(_make_release(draft=True), "1.0.0", REPO) is None
    assert svc.release_to_update(_make_release(prerelease=True), "1.0.0", REPO) is None
    assert svc.release_to_update(_make_release(tag="v1.0.0"), "1.0.0", REPO) is None
    info = svc.release_to_update(_make_release(tag="v1.1.0"), "1.0.0", REPO)
    assert info is not None
    assert info.version == "1.1.0"


def test_validate_download_url_rejects_untrusted_host():
    with pytest.raises(svc.AppUpdateError):
        svc.validate_download_url(f"https://evil.example/{REPO}/releases/download/v1.1.0/x.exe", REPO)
    with pytest.raises(svc.AppUpdateError):
        svc.validate_download_url(f"http://github.com/{REPO}/releases/download/v1.1.0/x.exe", REPO)


def test_release_to_update_rejects_oversized_asset():
    rel = _make_release(size=svc.MAX_INSTALLER_BYTES + 1)
    with pytest.raises(svc.AppUpdateError):
        svc.release_to_update(rel, "1.0.0", REPO)


def test_download_installer_requires_sha256_and_deletes_on_mismatch(tmp_path):
    payload = b"setupbytes"
    good_sha = hashlib.sha256(payload).hexdigest()

    # SHA-256 hic yoksa reddedilmeli
    no_sha = svc.release_to_update(_make_release(size=len(payload), digest=""), "1.0.0", REPO)
    with pytest.raises(svc.AppUpdateError):
        svc.download_installer(no_sha, dest_dir=tmp_path, opener=_opener_for({}), repo=REPO)

    # SHA-256 uyusmuyorsa dosya silinmeli
    bad_info = svc.release_to_update(_make_release(size=len(payload), digest="sha256:" + "0" * 64), "1.0.0", REPO)
    with pytest.raises(svc.AppUpdateError):
        svc.download_installer(
            bad_info,
            dest_dir=tmp_path,
            opener=_opener_for({bad_info.download_url: payload}),
            repo=REPO,
        )
    assert list(tmp_path.glob("*")) == []

    # Dogru SHA-256 ile indirme tamamlanmali
    good_info = svc.release_to_update(_make_release(size=len(payload), digest=f"sha256:{good_sha}"), "1.0.0", REPO)
    saved = svc.download_installer(
        good_info,
        dest_dir=tmp_path,
        opener=_opener_for({good_info.download_url: payload}),
        repo=REPO,
    )
    assert saved.read_bytes() == payload


def test_cleanup_update_dir_keeps_only_newer_installer_and_log(tmp_path):
    old = tmp_path / "BaglantiIndirici-Setup-0.9.0.exe"
    part = tmp_path / "BaglantiIndirici-Setup-1.1.0.exe.part"
    foreign = tmp_path / "random.exe"
    newer = tmp_path / "BaglantiIndirici-Setup-1.2.0.exe"
    log = tmp_path / svc.INSTALL_LOG_NAME
    for p in (old, part, foreign, newer, log):
        p.write_bytes(b"x")

    svc.cleanup_update_dir(current_version="1.0.0", directory=tmp_path)

    assert not old.exists()
    assert not part.exists()
    assert not foreign.exists()
    assert newer.exists()
    assert log.exists()


def test_launch_installer_falls_back_to_shell_execute_and_raises_blocked(tmp_path):
    installer = tmp_path / "BaglantiIndirici-Setup-1.1.0.exe"
    installer.write_bytes(b"x")
    blocked = OSError("blocked")
    blocked.winerror = 4551

    def _raise_blocked(*args, **kwargs):
        raise blocked

    # ShellExecute basariliysa hata yok
    svc.launch_installer(installer, popen=_raise_blocked, shell_execute=lambda _p, _a: 42)

    # Ikisi de engelliyse InstallerBlockedError
    with pytest.raises(svc.InstallerBlockedError):
        svc.launch_installer(installer, popen=_raise_blocked, shell_execute=lambda _p, _a: 5)

    # Desene uymayan ad reddedilir
    bad = tmp_path / "evil.exe"
    bad.write_bytes(b"x")
    with pytest.raises(svc.AppUpdateError):
        svc.launch_installer(bad, popen=_raise_blocked, shell_execute=lambda _p, _a: 42)
