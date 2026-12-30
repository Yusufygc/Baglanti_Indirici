# Bağlantı İndirici

[![Sürüm](https://img.shields.io/badge/s%C3%BCr%C3%BCm-1.1.1-22C55E?style=flat-square)](https://github.com/Yusufygc/Baglanti_Indirici/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/PySide6-6.8%20LTS-41CD52?style=flat-square&logo=qt&logoColor=white)](https://doc.qt.io/qtforpython-6/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%C2%B7%20macOS%20%C2%B7%20Linux-52525B?style=flat-square)](#kurulum)

**Bağlantı İndirici**, PySide6 (Qt6) ve `yt-dlp` üzerine kurulu modern bir masaüstü video/ses indirme uygulamasıdır. Karbon-Zümrüt koyu/açık tema, sıfır zıplamalı sabit aktivite paneli, kuyruk ve kalıcı SQLite geçmişi, tıkla-aç kompakt bubble, Chrome/Edge CDP tabanlı Instagram girişi, GitHub Releases uygulama içi güncelleme ve PyPI üzerinden `yt-dlp` oto-güncelleme özelliklerini tek bir sade arayüzde birleştirir.

> Windows odaklı paketlenir ve dağıtılır (kurulum sihirbazı + uygulama içi güncelleme + Instagram CDP girişi); kaynak koddan çalıştırıldığında Python, PySide6, `yt-dlp` ve FFmpeg bulunan macOS/Linux sistemlerinde de kullanılabilir.

<p align="center">
  <img src="docs/screenshots/main-dark.png" alt="Bağlantı İndirici — Koyu Tema" width="680" />
</p>

## İçindekiler

- [Ekran Görüntüleri](#ekran-görüntüleri)
- [Temel Özellikler](#temel-özellikler)
- [Desteklenen Platformlar](#desteklenen-platformlar)
- [Kurulum](#kurulum)
- [Kullanım](#kullanım)
- [Kompakt Mod](#kompakt-mod)
- [Instagram Girişi](#instagram-girişi)
- [Otomatik Güncellemeler](#otomatik-güncellemeler)
- [Proje Mimarisi](#proje-mimarisi)
- [Veri Saklama](#veri-saklama)
- [Geliştirme, Test ve CI/CD](#geliştirme-test-ve-cicd)
- [Paketleme ve Yayın](#paketleme-ve-yayın)
- [Sorun Giderme](#sorun-giderme)
- [Güvenlik ve Gizlilik](#güvenlik-ve-gizlilik)
- [Yol Haritası](#yol-haritası)
- [Yasal Not](#yasal-not)

## Ekran Görüntüleri

<table>
  <tr>
    <th align="center">Koyu Tema (Karbon-Zümrüt)</th>
    <th align="center">Açık Tema — Geçmiş ve Özel Ad</th>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/screenshots/main-dark.png" alt="Bağlantı İndirici Koyu Tema" width="420" />
    </td>
    <td align="center">
      <img src="docs/screenshots/main-light.png" alt="Bağlantı İndirici Açık Tema" width="420" />
    </td>
  </tr>
</table>

### Kompakt Mod (Tıkla-Aç Bubble)

<p align="center">
  <img src="docs/screenshots/compact-bubble.png" alt="Kompakt Mod — Daraltılmış, Açık ve Tamamlandı durumları" width="660" />
</p>

## Temel Özellikler

- **Video, Ses ve Playlist indirme:** Video (YouTube'da 1080p/4K ayrı `bestvideo+bestaudio` akışı öncelikli), Ses (MP3, 192 kbps) ve Playlist desteği.
- **Sıfır zıplamalı aktivite paneli:** `Tümü`, `Aktif` ve `Geçmiş` sekmeleri ile sayaçlar tek pencerede yer alır; pencere içeriği değişirken zıplama yaşanmaz.
- **`DownloadRowCard` kartları:** Her iş için platform renk şeridi, format rozeti (`MP4` / `MP3` / `Playlist`), ilerleme çubuğu, durum metni ve aksiyon butonları (`İptal et`, `Klasörde Göster`, `Tekrar İndir`).
- **Karbon-Zümrüt koyu/açık tema:** Windows koyu başlık çubuğu desteği (`DwmSetWindowAttribute`), kalıcı tema tercihi ve `IconManager` üzerinden 2x HiDPI dinamik renkli merkezi SVG ikon sistemi.
- **Kuyruk ve kalıcı geçmiş:** Sıralı kuyruk yönetimi (`max_concurrent=1`) ve tamamlanan indirmeleri saklayan SQLite geçmiş veritabanı.
- **Web fallback:** `yt-dlp`'nin doğrudan desteklemediği HTTP/HTTPS sayfalarında `WebMediaExtractor` ile sayfa içindeki medya kaynaklarını arar.
- **Tıkla-aç Kompakt Mod:** Her zaman üstte duran, sürüklenebilir yuvarlak bubble; tek tıkla URL girişi açılır, indirme tamamlanınca/başarısız olunca görsel geri bildirim verir.
- **Instagram girişi:** Kullanıcının kendi Chrome veya Edge tarayıcısını Chrome DevTools Protocol (CDP) üzerinden ayrı bir profille sürer; şifre uygulamada saklanmaz.
- **Çift otomatik güncelleme:**
  - **Uygulama içi güncelleme:** GitHub Releases denetimi, SHA-256 doğrulamalı indirme ve sessiz Inno Setup kurulumu.
  - **`yt-dlp` oto-güncelleme:** PyPI üzerinden yeni sürüm kontrolü ve `~/.baglanti_indirici/lib/yt_dlp/` içine harici kurulum.
- **Çökme güvenliği ve loglama:** Global `sys.excepthook`, `faulthandler` native crash dump (`native_crash.log`) ve dosya tabanlı günlük kaydı (`~/.baglanti_indirici/logs/app.log`).

## Desteklenen Platformlar

Platform algılama, renk şeridi ve format politikaları `core/platform/registry.py` içindeki `PlatformRegistry` ve `PlatformProfile` yapıları ile yönetilir.

| Platform | Alan Adları | Format Politikası |
|---|---|---|
| YouTube | `youtube.com`, `youtu.be` | `youtube_format_policy` (`bestvideo[ext=mp4]+bestaudio[ext=m4a]` öncelikli) |
| TikTok | `tiktok.com` | Varsayılan (`MP4` / `MP3`) |
| Instagram | `instagram.com` | Varsayılan (gerekirse CDP oturum çerezleri ile) |
| Facebook | `facebook.com`, `fb.watch` | Varsayılan |
| X (Twitter) | `twitter.com`, `x.com` | Varsayılan |
| Pinterest | `pinterest.com`, `pin.it` | Varsayılan |
| Twitch | `twitch.tv` | Varsayılan |
| SoundCloud | `soundcloud.com` | Varsayılan |
| Genel Web | Diğer HTTP/HTTPS URL'leri | `yt-dlp`, gerekirse `WebMediaExtractor` fallback |

## Kurulum

### A) Windows Kurulum Sihirbazı (Önerilen)

Son kullanıcılar için Python veya FFmpeg kurulumu gerekmez; gerekli tüm bileşenler paket içinde gelir:

1. [GitHub Releases](https://github.com/Yusufygc/Baglanti_Indirici/releases/latest) sayfasından `BaglantiIndirici-Setup-1.1.1.exe` dosyasını indirin (isteğe bağlı olarak yanındaki `.sha256` özetiyle doğrulayın).
2. Kurulum sihirbazını çalıştırıp kurulumu tamamlayın (yönetici izni istemez).
3. Masaüstü kısayolundan veya Başlat menüsünden uygulamayı başlatın.

### B) Kaynak Koddan Kurulum (Geliştiriciler / macOS & Linux)

#### Sistem Gereksinimleri

- Python **3.10+** (Windows paketleme ve CI ortamı: **3.13**)
- PySide6 **6.8 LTS** (`>=6.8,<6.9` olarak sabitlenmiştir; bkz. [Sorun Giderme](#sorun-giderme))
- `yt-dlp>=2025.1.1`
- **FFmpeg** (video/ses birleştirme ve MP3 dönüştürme için gerekli)
- Instagram girişi için kurulu **Chrome** veya **Edge** (Windows)

#### Kurulum Adımları

```bash
git clone https://github.com/Yusufygc/Baglanti_Indirici.git
cd Baglanti_Indirici
```

Temiz bir sanal ortam oluşturun (Windows derlemesi için Conda **önerilmez**, python.org Python ile `.venv` kullanın):

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

Bağımlılıkları yükleyin:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Geliştirme ve test araçlarıyla (`pytest`, `ruff`) kurmak için:

```bash
python -m pip install -r requirements-dev.txt
```

#### FFmpeg Kurulumu

- **Windows:** [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) veya [BtbN](https://github.com/BtbN/FFmpeg-Builds/releases) üzerinden indirdiğiniz gerçek `ffmpeg.exe` dosyasını proje kök dizinine kopyalayın (veya `C:\ffmpeg\bin` dizinini `PATH`'e ekleyin).
- **macOS:** `brew install ffmpeg`
- **Ubuntu/Debian:** `sudo apt update && sudo apt install ffmpeg`

Uygulama FFmpeg'i şu sırayla arar:

1. PyInstaller paketi içindeki `ffmpeg.exe` (`_MEIPASS`)
2. Çalıştırılabilir dosya / uygulama kök dizinindeki `ffmpeg.exe`
3. Geliştirme ortamında proje kök dizinindeki `ffmpeg.exe`
4. `C:\ffmpeg\bin\ffmpeg.exe`
5. Sistem `PATH` içindeki `ffmpeg`

#### Çalıştırma

```bash
python main.py
```

## Kullanım

1. Üstteki URL kutusuna bağlantıyı yapıştırın. Desteklenen bir adres algılandığında sağda renkli **platform rozeti** görünür ve **İndir** butonu etkinleşir.
2. **İndir** butonuna tıklayın veya `Enter` tuşuna basın.
3. Altındaki araç çubuğundan format seçin:
   - **Video:** En yüksek kaliteli MP4 çıktıyı hedefler.
   - **Ses (MP3):** Sesi 192 kbps MP3 olarak çıkarır.
   - **Playlist:** Oynatma listesindeki içerikleri sırayla indirir (`Özel ad` alanı bu modda devre dışı kalır).
4. **Klasör chip'i** (varsayılan `Downloads`) ile hedef klasörü değiştirin; tam yol yalnızca araç ipucunda gösterilir.
5. İsterseniz **Özel ad** butonuna tıklayarak açılan satırdan özel dosya adı belirleyin.
6. Aktivite panelindeki sekmelerden indirmeleri yönetin:
   - **Tümü:** Aktif işler ve tamamlanan geçmiş birlikte listelenir.
   - **Aktif:** Kuyrukta bekleyen veya indirilen işler gösterilir (`İptal et` butonu).
   - **Geçmiş:** Başarıyla tamamlanan indirmeler listelenir (`Klasörde Göster`, `Tekrar İndir` ve `Temizle` butonları).

## Kompakt Mod

Üst sağdaki kompakt mod simgesine tıklayarak uygulama, her zaman üstte duran küçük yuvarlak bir bubble'a küçültülebilir (`ui/window/compact_bubble.py`):

- **Kısa tık:** Bubble'ı açar/kapatır. Ekranın sağ kenarına yakınsa sola, diğer durumlarda sağa doğru akıllıca genişler.
- **Basılı tutup sürükleme (>5 px eşik):** Ekranın istediğiniz yerine taşır; konum aynı oturum boyunca korunur.
- **Açıkken:** URL yapıştırıp `Enter` tuşuna bastığınızda bağlantı doğrudan mevcut format/klasör ayarlarıyla kuyruğa eklenir ve `"Kuyruğa eklendi"` geri bildirimi gösterilir.
- **Kontroller:** `⤢` butonu ana pencereye döndürür, `✕` butonu veya `Esc` tuşu bubble'ı daraltır.
- **İndirme sonucu:** İş tamamlandığında yeşil + tik, başarısız olduğunda kırmızı + çarpı geri bildirimi gösterilir.

Ayrıntılar: [docs/wiki/kompakt_mod.md](docs/wiki/kompakt_mod.md).

## Instagram Girişi

Instagram'ın giriş gerektiren içeriklerini (Reels, gönderiler vb.) indirebilmek için:

1. Üst araç çubuğundaki **Instagram Giriş** butonuna tıklayın (oturum varsa buton **Instagram Bağlı** olarak görünür).
2. Uygulama, kurulu Chrome'u (yoksa Edge) **ayrı bir profille** başlatır.
3. Açılan gerçek tarayıcıda hesabınıza giriş yapın (2FA, passkey ve doğrulamalar doğal biçimde çalışır).
4. Giriş algılandığında pencere otomatik kapanır; HttpOnly `sessionid` dahil oturum çerezleri Chrome DevTools Protocol (CDP) üzerinden bellekte okunarak `~/.baglanti_indirici/instagram_cookies.txt` dosyasına kaydedilir.

Şifreniz uygulamaya **hiçbir zaman** ulaşmaz ve saklanmaz. Ayrıntılar: [docs/wiki/instagram_login.md](docs/wiki/instagram_login.md).

## Otomatik Güncellemeler

### Uygulama İçi Güncelleme (GitHub Releases)

- Uygulama açıldıktan 3 saniye sonra `Yusufygc/Baglanti_Indirici` deposundaki en son Release'i arka planda denetler.
- Yeni bir sürüm varsa `AppUpdateDialog` açılır; sürüm notlarını görüntüleyebilir, **Bu Sürümü Atla**, **Daha Sonra** veya **Güncelle** seçeneklerini kullanabilirsiniz.
- Kurulum dosyası yalnızca güvenilir GitHub HTTPS alan adlarından indirilir; **dosya boyutu** ve **SHA-256 özeti** doğrulanmadan başlatılmaz.
- Doğrulama başarılı olunca Inno Setup kurulum sihirbazı sessizce (`/SILENT /SUPPRESSMSGBOXES /CLOSEAPPLICATIONS`) çalışır ve güncelleme sonrası uygulamayı yeniden başlatır.
- Tercihler `~/.baglanti_indirici/updates.json` dosyasında tutulur. Geliştirme/test sırasında `BAGLANTIINDIRICI_NO_UPDATE_CHECK=1` ortam değişkeniyle denetim tamamen kapatılabilir.

### `yt-dlp` Oto-Güncelleme (PyPI)

- Uygulama açılışta PyPI üzerindeki en yeni `yt-dlp` sürümünü kontrol eder.
- Yeni sürüm bulunduğunda durum çubuğunda **Güncelle** butonu görünür; onay verildiğinde paket güvenli staging + rename yöntemiyle `~/.baglanti_indirici/lib/yt_dlp/` altına kurulur.
- Bu kopya exe yanındaki gömülü `lib/yt_dlp/` yedeğine göre öncelikli yüklenir; uygulamayı yeniden derlemeden güncel kalmanızı sağlar.

Ayrıntılar: [docs/wiki/yt_dlp_oto_guncelleme.md](docs/wiki/yt_dlp_oto_guncelleme.md).

## Proje Mimarisi

Arayüz, iş mantığı ve paketleme katmanları birbirinden ayrılmıştır:

```text
Baglanti_Indir/
├── main.py
├── version.py
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── requirements-build.txt
├── build_exe.py
├── build_installer.py
├── build_verify.py
├── packaging/
│   ├── BaglantiIndirici.iss
│   ├── launcher.py
│   ├── launcher.sha256
│   └── launcher_version_info.txt
├── tools/
│   └── release.py
├── .github/workflows/
│   ├── ci.yml
│   └── release.yml
├── core/
│   ├── config.py
│   ├── logger.py
│   ├── settings.py
│   ├── domain/
│   ├── download/
│   ├── history/
│   ├── instagram/
│   ├── platform/
│   ├── queue/
│   ├── update/
│   └── web/
├── ui/
│   ├── assets/
│   │   ├── fonts/
│   │   ├── font_manager.py
│   │   └── icons.py
│   ├── themeing/
│   │   ├── font_profiles.py
│   │   ├── style_sections.py
│   │   ├── styles.py
│   │   └── theme.py
│   ├── widgets/
│   │   ├── components.py
│   │   └── download_row.py
│   └── window/
│       ├── compact_bubble.py
│       ├── controller.py
│       ├── instagram_login_dialog.py
│       ├── main_window.py
│       └── update_dialog.py
├── icons/
├── docs/
│   ├── screenshots/
│   └── wiki/
└── tests/
```

| Katman | Sorumluluk |
|---|---|
| `core/domain` | Saf veri modelleri: `DownloadOptions`, `DownloadJob`, `DownloadMode`, `JobStatus`, `PlatformProfile`. |
| `core/platform` | `PlatformRegistry` (`registry.py`) ve geriye uyumlu `PlatformService` (`service.py`). |
| `core/download` | `DownloadEngine`, `yt_dlp_client.py`, `QThread` tabanlı `worker.py`, `progress.py`, `errors.py` ve uyumluluk facade'i `service.py`. |
| `core/queue` | `DownloadQueueService`: kuyruğa ekleme, sıralı çalıştırma, duraklatma/devam, ilerleme ve tekrar deneme. |
| `core/history` | `HistoryRepository`: yalnızca başarıyla tamamlanan indirmeleri saklayan SQLite deposu. |
| `core/instagram` | `session.py`: Qt bağımlılığı olmayan çerez okuma/yazma ve CDP çerez dönüştürme yardımcıları. |
| `core/update` | GitHub Releases uygulama güncelleyicisi (`app_update_service.py`, `app_update_worker.py`) ve PyPI `yt-dlp` güncelleyicisi (`yt_dlp_updater.py`, `pypi_client.py`, `worker.py`). |
| `core/web` | `WebMediaExtractor`: doğrudan medya URL'leri ve HTML/script/iframe içi medya taraması. |
| `ui/window` | `MainWindow`, `MainWindowController`, `CompactBubble`, `InstagramLoginDialog`, `AppUpdateDialog`. |
| `ui/widgets` | `DownloadRowCard`, `ModernButton`, `ModernInput`, `SegmentControl`, `ModernCard`, `HeaderLabel`. |
| `ui/themeing` | `DARK_THEME`/`LIGHT_THEME` token'ları, QSS bölümleri, `StyleManager` ve font profilleri. |
| `ui/assets` | `FontManager` ve 2x HiDPI SVG ikon yöneticisi `IconManager`. |

## Veri Saklama

Uygulama `Program Files` gibi salt-okunur konumlara kurulsa bile sorunsuz çalışır; tüm kullanıcı verisi `~/.baglanti_indirici/` altında (veya `BAGLANTIINDIRICI_HOME` ortam değişkeninin gösterdiği klasörde) saklanır:

- **İndirilen dosyalar:** Kullanıcının seçtiği hedef klasör (varsayılan `~/Downloads`).
- **Geçmiş veritabanı:** `~/.baglanti_indirici/history.sqlite3`.
- **Ayarlar (tema tercihi):** `~/.baglanti_indirici/settings.json`.
- **Güncelleme tercihleri:** `~/.baglanti_indirici/updates.json`.
- **Günlükler:** `~/.baglanti_indirici/logs/app.log` ve `native_crash.log`.
- **Instagram oturumu:** `~/.baglanti_indirici/instagram_cookies.txt` ve `webprofile/`.
- **`yt-dlp` güncelleme kopyası:** `~/.baglanti_indirici/lib/yt_dlp/`.

## Geliştirme, Test ve CI/CD

### Lint ve Test

Proje Python 3.10 hedefler (`pyproject.toml` içinde Ruff `line-length = 100`, `target-version = "py310"`).

```bash
python -m ruff check .
python -m pytest
```

Son doğrulama sonucu:

```text
99 passed in 1.61s
```

### CI/CD

- **CI (`.github/workflows/ci.yml`):** `main` dalına ve `v*` etiketlerine yapılan push ve pull request'lerde `windows-latest` / Python 3.13 üzerinde `ruff check .`, `pytest -q` ve `pip-audit` güvenlik taramasını çalıştırır.
- **Release (`.github/workflows/release.yml`):** `v*` etiketi push'landığında etiket/`version.py` uyumunu doğrular, testleri koşar, gerçek `ffmpeg.exe` paketleyerek kurulum sihirbazını derler ve GitHub Release oluşturur.

### Font Profilleri

Aktif font profili `ui/themeing/font_profiles.py` içinde tanımlıdır. Varsayılan profil `"system"` (`Segoe UI` + `JetBrains Mono`) olarak ayarlıdır; diğer seçenekler:

- `modern` (`Inter Variable`)
- `playful` (`Nunito`)
- `elegant` (`Cormorant Garamond`)
- `classic` (`Playfair Display`)
- `italic_classic` (`Cormorant Garamond` italik tercihli)

### Yeni Platform Ekleme

1. `core/platform/registry.py` içindeki `default_profiles()` listesine yeni bir `PlatformProfile` ekleyin.
2. Gerekirse platforma özel bir `format_policy` fonksiyonu tanımlayın.
3. `tests/test_platform_registry.py` veya `tests/test_platforms.py` içine test ekleyin.

## Paketleme ve Yayın

Windows paketleme için temiz `.venv` içine `requirements-build.txt` (`pyinstaller==6.21.0`) kurulur ve proje kökünde gerçek `ffmpeg.exe` bulunur.

### Kararlı Exe (`build_exe.py`)

```powershell
python build_exe.py
```

- Yalnızca sabit başlatıcıyı (`packaging/launcher.py`) derler; uygulama kodu `_internal` altında `.pyc` (`--debug=noarchive`) olarak durur.
- `SOURCE_DATE_EPOCH` ve sabit sürüm bilgisiyle her sürümde bayt bayt aynı exe üretmeyi hedefler.
- Üretilen exe'nin SHA-256 özeti `packaging/launcher.sha256` ile doğrulanır; farklıysa derleme durur.
- Kullanılmayan Qt DLL/klasörlerini budar (`Qt6WebSockets` ve `Qt6Network` Instagram CDP girişi için korunur).
- Harici güncellenebilir yedek olarak `dist/BaglantiIndirici/lib/yt_dlp/` kopyasını oluşturur.

### Kurulum Sihirbazı (`build_installer.py`)

Inno Setup 6 (`ISCC.exe`) kurulu olmalıdır:

```powershell
python build_installer.py
```

Sırasıyla `build_exe.py` çalıştırır, `build_verify.py` ile açılış doğrulaması yapar, `packaging/BaglantiIndirici.iss` üzerinden Türkçe kurulum sihirbazını derler ve `.sha256` özet dosyasını üretir:

- Çıktı: `dist/installer/BaglantiIndirici-Setup-<sürüm>.exe` ve `.sha256`
- Eski kurulum dosyaları otomatik temizlenir.

### Sürüm Yayınlama (`tools/release.py`)

```powershell
python tools/release.py 1.1.2
```

Komut yalnızca `main` dalında ve temiz çalışma ağacında çalışır; `version.py`, `pyproject.toml` ve `README.md` sürüm rozetini günceller, `chore(release): vX.Y.Z` commit'i ve açıklamalı etiket oluşturur (push yapmaz).

Ayrıntılar: [docs/wiki/paketleme.md](docs/wiki/paketleme.md).

## Sorun Giderme

- **`DLL load failed while importing QtWidgets` (derlenmiş exe):** PySide6 6.9+ ile PyInstaller 6.21 arasında shiboken/Qt6 uyumsuzluğu vardır. `requirements.txt` içindeki `PySide6>=6.8,<6.9` sabitini yükseltmeyin.
- **`PermissionError [WinError 5]`:** Güncel sürümler tüm kullanıcı verisini `~/.baglanti_indirici/` altına yazar; Program Files dizinine yazma denemesi yapılmaz.
- **FFmpeg bulunamıyor:** Gerçek `ffmpeg.exe` dosyasını proje köküne koyun veya `PATH`'e ekleyin (`ffmpeg -version` ile doğrulayın).
- **Instagram girişi "Chrome veya Edge bulunamadı":** Standart kurulum konumlarında Chrome veya Edge bulunmalıdır.
- **Windows güncelleme dosyasını geçici olarak engelliyor (Akıllı Uygulama Denetimi):** `AppUpdateDialog` engelin kalkmasını periyodik olarak bekler; isterseniz **Beklemeyi Bırak** ve **Klasörde Göster** ile dosyayı elle çalıştırabilirsiniz.
- **Web fallback kaynak bulamıyor:** DRM, token veya oturum korumalı sayfalarda `WebMediaExtractor` medya URL'si bulamayabilir.
- **Geçmiş temizleme:** Aktivite panelindeki `Geçmiş` veya `Tümü` sekmesinde **Temizle** butonunu kullanın; elle silmek için uygulama kapalıyken `~/.baglanti_indirici/history.sqlite3` dosyasını kaldırın.

## Güvenlik ve Gizlilik

- Klasör chip'i arayüzde yalnızca klasör adını gösterir (tam profil yolu gizli tutulur; araç ipucunda görünür).
- İndirme URL'leri ve tamamlanan indirme kayıtları yalnızca yerel SQLite veritabanında tutulur.
- Instagram girişinde şifre uygulamaya hiç ulaşmaz; yalnızca oturum çerezleri (`sessionid` dahil) yerel olarak `~/.baglanti_indirici/instagram_cookies.txt` içinde saklanır.
- Uygulama içi güncellemeler HTTPS alan adı, dosya boyutu ve SHA-256 doğrulamasından geçirilmeden çalıştırılmaz.

## Yol Haritası

- Paralel indirme sayısı ayarı
- Seçilebilir kalite profilleri (1080p, 720p, en iyi, düşük boyut)
- Ses bitrate seçimi
- Altyazı ve kapak görseli indirme
- Ayarlar sayfası (güncelleme denetimi, varsayılan klasör ve tema)
- Geçmiş arama ve filtreleme
- Kompakt bubble konumunun oturumlar arası hatırlanması

## Yasal Not

Bu proje eğitim ve kişisel kullanım amacıyla geliştirilmiştir. İndirdiğiniz içeriklerde ilgili platformların kullanım şartlarına, telif hakkı kurallarına ve yerel mevzuata uymak tamamen kullanıcının sorumluluğundadır.
