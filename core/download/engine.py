import glob
import os
import re
from dataclasses import replace

from core.platform.service import PlatformService
from core.web.extractor import USER_AGENT, WebMediaExtractor

from .errors import DownloadError
from .progress import ProgressFormatter


class CancelledDownload(Exception):
    pass


class DownloadEngine:
    def __init__(self, yt_dlp_client=None, web_extractor=None, platform_service=None):
        if yt_dlp_client is None:
            from .yt_dlp_client import YtDlpClient
            yt_dlp_client = YtDlpClient()

        self.yt_dlp_client = yt_dlp_client
        self.web_extractor = web_extractor or WebMediaExtractor
        self.platform_service = platform_service or PlatformService
        self._partial_files = set()

    def cancel(self):
        self.yt_dlp_client.cancel()

    def run(self, request, events, is_cancelled):
        self._partial_files = set()
        normalized_url = self.platform_service.normalize_url(request.url)
        platform = self.platform_service.detect(normalized_url)
        if not self.platform_service.is_supported(platform):
            raise DownloadError(f"Geçersiz veya desteklenmeyen URL: {normalized_url}")

        request = replace(request, url=normalized_url, platform=platform)
        events.platform_detected(platform)

        target_dir = self._prepare_directory(request.download_dir, platform)
        events.folder_prepared(target_dir)
        events.started("İndirme başlatılıyor...")
        self._raise_if_cancelled(is_cancelled)

        try:
            try:
                self._download(request, target_dir, events, is_cancelled)
            except DownloadError as exc:
                if platform != "Web" or "Unsupported URL" not in str(exc):
                    raise
                self._raise_if_cancelled(is_cancelled)
                self._download_with_web_fallback(request, target_dir, events, is_cancelled)
        except CancelledDownload:
            # Iptal edildiginde indirilenler klasorunde kalan yarim/bozuk
            # dosyalari (.part, .ytdl, fragment'lar) temizle.
            self._cleanup_partial_files()
            raise

    def _download(self, request, target_dir, events, is_cancelled, url=None, http_headers=None):
        options = self.yt_dlp_client.build_options(
            request,
            target_dir,
            self._output_template(request, target_dir),
            self._progress_hook(events, is_cancelled),
            http_headers=http_headers,
        )
        self.yt_dlp_client.download(url or request.url, options)

    def _download_with_web_fallback(self, request, target_dir, events, is_cancelled):
        events.started("Sayfa analiz ediliyor...")
        if self.web_extractor is WebMediaExtractor:
            result = self.web_extractor.extract(request.url, is_cancelled=is_cancelled)
        else:
            result = self.web_extractor.extract(request.url)
        if not result:
            raise DownloadError(
                "Bu sayfada indirilebilir video kaynağı bulunamadı veya kaynak korumalı."
            )

        self._raise_if_cancelled(is_cancelled)
        events.started("Video kaynağı bulundu...")
        fallback_request = replace(request, platform="Web")
        events.started("İndiriliyor...")
        self._download(
            fallback_request,
            target_dir,
            events,
            is_cancelled,
            url=result.media_url,
            http_headers={
                "User-Agent": USER_AGENT,
                "Referer": request.url,
            },
        )

    def _progress_hook(self, events, is_cancelled):
        def hook(data):
            # Yarim dosya yollarini iptal kontrolunden ONCE kaydet ki iptal
            # aninda hangi dosyalarin silinecegi bilinsin.
            self._record_partial(data)
            self._raise_if_cancelled(is_cancelled)
            title = data.get("info_dict", {}).get("title")
            if title:
                events.title_detected(str(title))
            formatted = ProgressFormatter.from_yt_dlp(data)
            if formatted:
                percent, message = formatted
                events.progress(percent, message)

        return hook

    def _record_partial(self, data):
        for key in ("tmpfilename", "filename"):
            path = data.get(key)
            if path:
                self._partial_files.add(path)

    def _cleanup_partial_files(self):
        for path in list(self._partial_files):
            for candidate in self._partial_candidates(path):
                try:
                    if os.path.isfile(candidate):
                        os.remove(candidate)
                except OSError:
                    pass  # silme basarisiz olursa sessizce gec (dosya kilitli vb.)
        self._partial_files.clear()

    @staticmethod
    def _partial_candidates(path):
        # yt-dlp'nin biraktigi yarim/gecici dosyalar: hedef dosyanin kendisi +
        # .part / .ytdl / .temp uzantilari + parcali (fragment) indirmeler.
        candidates = {path, path + ".part", path + ".ytdl", path + ".temp"}
        candidates.update(glob.glob(glob.escape(path) + ".part-Frag*"))
        if path.endswith(".part"):
            candidates.add(path[:-len(".part")])
        return candidates

    @staticmethod
    def _prepare_directory(download_dir, platform_name):
        if os.path.basename(download_dir).lower() == platform_name.lower():
            return download_dir

        target_path = os.path.join(download_dir, platform_name)
        os.makedirs(target_path, exist_ok=True)
        return target_path

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        # Yol ayraclarini, Windows yasak karakterlerini ve kontrol karakterlerini temizle.
        cleaned = name.replace("..", "_")
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", cleaned)
        cleaned = " ".join(cleaned.split()).strip(" .")
        if not cleaned.strip("_."):
            return ""
        # yt-dlp outtmpl icinde '%' karakteri format alani olarak yorumlanmasin.
        return cleaned.replace("%", "%%")

    @staticmethod
    def _output_template(request, target_dir):
        suffix = "video" if request.mode == "video" else "audio"
        extension = "%(ext)s"

        if request.is_playlist:
            return os.path.join(
                target_dir,
                "%(playlist_title)s",
                f"%(playlist_index)02d - %(title)s_{suffix}.{extension}",
            )
        if request.filename:
            safe_name = DownloadEngine._sanitize_filename(request.filename)
            if safe_name:
                return os.path.join(target_dir, f"{safe_name}_{suffix}.{extension}")
        return os.path.join(target_dir, f"%(title)s_{suffix}.{extension}")

    @staticmethod
    def _raise_if_cancelled(is_cancelled):
        if is_cancelled():
            raise CancelledDownload
