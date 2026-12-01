# wav2flac_V7.py
"""
wav2flac_V7: 整合 WAC_3_FLAC 與 wav2flac_V6 功能的音訊轉檔、標籤補完、封面管理與驗證工具。

主要功能：
1. 雙向轉檔：
   - 非 FLAC（WAV/MP3/M4A 等） -> FLAC（壓縮等級 5；>8 聲道如 7.1.4 自動降混為立體聲 2ch）
   - FLAC -> WAV（16-bit PCM）
2. 標籤補完與簡轉繁（OpenCC s2t）：
   - 優先讀取來源檔標籤，缺失時從資料夾結構與檔名解析 title / artist / album / albumartist / date / tracknumber
3. 封面管理與追蹤：
   - 優先採用來源資料夾封面（cover/封面 優先），其次提取來源檔內嵌封面，並標準化為 JPEG 透過 mutagen 寫入 FLAC
   - 無封面檔案記錄至 NoCover_List.txt（執行緒安全）
   - 後處理自動提取各專輯 cover.jpg 並產生子資料夾清單 .txt
4. 完整 CLI 與防呆：
   - 支援 --input / --output-flac / --output-wav / --no-cover-list / --ffmpeg / --ffprobe / --workers / --dry-run / --verify / --no-verify / --delete-source-flac / --no-s2t / --refresh-tags / --no-embed-cover
5. 自動驗證機制：
   - 逐檔驗證目標檔完整性、標籤一致性與封面嵌入狀態
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    import filetype
except ImportError:
    filetype = None

try:
    from opencc import OpenCC
    _CC = OpenCC('s2t')
except ImportError:
    _CC = None

from mutagen import File as MutagenFile
from mutagen.flac import FLAC, Picture
from mutagen.id3 import TIT2, TPE1, TRCK
from mutagen.wave import WAVE

if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')


# ==========================================
# 預設設定區
# ==========================================
INPUT_DIR = Path(r"D:\Music\Working\TBD_FLAC")
OUTPUT_FLAC_DIR = Path(r"D:\Music\FLAC")
OUTPUT_WAV_DIR = Path(r"D:\Music\WAV")

FFMPEG_PATH = Path(r"D:\Music\Tootkit\ID3_CLI\FFmpeg\ffmpeg.exe")
FFPROBE_PATH = Path(r"D:\Music\Tootkit\ID3_CLI\FFmpeg\ffprobe.exe")

NO_COVER_LIST = Path(r"D:\Download\NoCover_List.txt")
NO_COVER_SET: set[str] = set()
NO_COVER_LOCK = threading.Lock()

DRY_RUN = False
DELETE_SOURCE_FLAC = False
ENABLE_S2T = True
REFRESH_TAGS = False   # 輸出檔已存在時是否重寫標籤/封面
EMBED_COVER = True     # 是否將封面嵌入 FLAC

COVER_CACHE: dict[str, tuple[bytes, str, str] | None] = {}
COVER_CACHE_LOCK = threading.Lock()
COLLISIONS: set[str] = set()

SUPPORTED_EXTENSIONS = {
    '.mp3', '.wav', '.aac', '.flac', '.ogg',
    '.m4a', '.wma', '.aiff', '.alac', '.opus',
}

IMAGE_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.webp', '.bmp',
    '.tiff', '.gif',
}

VIDEO_SUFFIXES = {
    '.mp4', '.mkv', '.mov', '.avi', '.ts', '.m2ts',
    '.wmv', '.flv', '.f4v',
}

AUDIO_FORMATS = {
    'mp3', 'wav', 'flac', 'ogg', 'm4a', 'aac', 'opus',
    'aiff', 'mka', 'asf', 'wma', 'webm',
}

VIDEO_FORMATS = {
    'mp4', 'mkv', 'mov', 'avi', 'ts', 'm2ts',
    'wmv', 'flv', 'f4v',
}


# ==========================================
# 字串與路徑輔助函式
# ==========================================
def to_trad(text: str) -> str:
    """若啟用簡轉繁且 opencc 可用，則轉換為繁體中文。"""
    if ENABLE_S2T and _CC is not None and text:
        return _CC.convert(text)
    return text


def clean_tag(value: str | None) -> str:
    """
    標籤文字清理：僅簡轉繁 + 去除前後空白。
    不做 NFKD 正規化、也不移除任何標點（保留 `：`、`……`、`:` 等原始字元）。
    """
    if not value:
        return ""
    return to_trad(value).strip()


def clean_directory_name(name: str) -> str:
    """從資料夾名稱衍生標籤文字：移除書名號/括號、壓縮空白，並簡轉繁。"""
    name = re.sub(r'[《》「」【】（）()［］\[\]]', '', name)
    name = re.sub(r'\s+', ' ', name)
    return clean_tag(name)


def parse_flac_filename(filename: str) -> tuple[str | None, str | None]:
    match = re.match(r'^(\d+)[\s,.\-]*(.+)\.flac$', filename, re.IGNORECASE)
    if match:
        track_no = str(int(match.group(1)))
        title = match.group(2).strip()
        return track_no, title
    return None, None


def is_under(path: Path, base: Path) -> bool:
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except Exception:
        return False


def delete_if_exists(path: Path | None) -> None:
    if path is None:
        return
    try:
        if path.is_file():
            path.unlink()
    except Exception:
        pass


def ensure_directory(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        return path.is_dir()
    except Exception as e:
        print(f"❌ 建立目錄失敗：{path} ({e})")
        return False


def safe_relative_parent(file_path: Path, root: Path) -> Path:
    try:
        rel = file_path.parent.relative_to(root)
    except Exception:
        try:
            rel = Path(os.path.relpath(file_path.parent, root))
        except Exception:
            return Path('.')

    parts = [p for p in rel.parts if p not in ('', '.', '..')]
    return Path(*parts) if parts else Path('.')


def join_under(base: Path, rel: Path) -> Path:
    if rel == Path('.') or str(rel) == '.':
        return base
    return base / rel


def safe_file_name(name: str) -> str:
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name)
    safe = safe.strip(' \t').rstrip('. ')
    if not safe:
        safe = 'unnamed'
    return safe[:150]


def sanitize_directory_name(name: str) -> str:
    return safe_file_name(name)


# ==========================================
# FFprobe 偵測函式
# ==========================================
def probe_format(file_path: Path) -> str:
    try:
        result = subprocess.run(
            [
                str(FFPROBE_PATH), '-v', 'error',
                '-show_entries', 'format=format_name',
                '-of', 'csv=p=0',
                str(file_path),
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding='utf-8', errors='ignore',
        )
        return result.stdout.strip().lower()
    except Exception as e:
        print(f"⚠️ ffprobe 錯誤：{file_path.name} ({e})")
        return ""


def probe_format_tags(file_path: Path) -> dict[str, str]:
    """
    以 ffprobe 讀取容器層級標籤（含 WAV 的 RIFF LIST/INFO，mutagen 讀不到）。
    回傳 key 皆為小寫的 dict。
    """
    try:
        result = subprocess.run(
            [
                str(FFPROBE_PATH), '-v', 'error',
                '-show_entries', 'format_tags',
                '-of', 'json',
                str(file_path),
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding='utf-8', errors='ignore',
        )
        data = json.loads(result.stdout or '{}')
        tags = data.get('format', {}).get('tags', {}) or {}
        return {str(k).lower(): str(v) for k, v in tags.items()}
    except Exception:
        return {}


def probe_channels(file_path: Path) -> int | None:
    """以 ffprobe 取得第一條音訊串流的聲道數；失敗回傳 None。"""
    try:
        result = subprocess.run(
            [
                str(FFPROBE_PATH), '-v', 'error',
                '-select_streams', 'a:0',
                '-show_entries', 'stream=channels',
                '-of', 'csv=p=0',
                str(file_path),
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding='utf-8', errors='ignore',
        )
        out = result.stdout.strip().splitlines()
        return int(out[0].strip().rstrip(',')) if out else None
    except Exception:
        return None


def probe_has_audio_stream(file_path: Path) -> bool:
    try:
        result = subprocess.run(
            [
                str(FFPROBE_PATH), '-v', 'error',
                '-select_streams', 'a:0',
                '-show_entries', 'stream=codec_type',
                '-of', 'csv=p=0',
                str(file_path),
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding='utf-8', errors='ignore',
        )
        return result.stdout.strip().lower() == 'audio'
    except Exception:
        return False


def probe_has_image_stream(file_path: Path) -> bool:
    """檢查檔案是否含有 attached_pic 或常見圖片編碼的視訊串流。"""
    try:
        result = subprocess.run(
            [
                str(FFPROBE_PATH), '-v', 'error',
                '-select_streams', 'v:0',
                '-show_entries', 'stream=codec_name:stream_disposition=attached_pic',
                '-of', 'csv=p=0',
                str(file_path),
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding='utf-8', errors='ignore',
        )
        out = result.stdout.strip().lower()
        if not out:
            return False
        parts = [p.strip() for p in out.split(',')]
        codec = parts[0] if parts else ''
        attached = parts[1] if len(parts) > 1 else '0'
        return attached == '1' or codec in {'mjpeg', 'png', 'webp', 'bmp', 'gif', 'tiff'}
    except Exception:
        return False


def valid_output_file(path: Path) -> bool:
    if path is None or not path.is_file() or path.stat().st_size == 0:
        return False
    fmt = probe_format(path)
    suffix = path.suffix.lower()
    if suffix == '.wav':
        return fmt == 'wav'
    if suffix == '.flac':
        return fmt == 'flac'
    return True


def is_audio_by_content(file_path: Path) -> bool:
    try:
        if filetype is not None:
            kind = filetype.guess(file_path)
            if kind and kind.mime.startswith('audio/'):
                return True
    except Exception:
        pass

    fmt = probe_format(file_path)
    if fmt in VIDEO_FORMATS:
        return False
    if fmt in AUDIO_FORMATS:
        return True
    return probe_has_audio_stream(file_path)


def scan_audio_files(input_path: Path) -> list[Path]:
    audio_files: list[Path] = []
    out_dirs = {OUTPUT_FLAC_DIR.resolve(), OUTPUT_WAV_DIR.resolve()}
    for root, dirs, files in os.walk(input_path):
        # 預先剪枝輸出目錄，避免逐檔 resolve
        dirs[:] = [d for d in dirs if (Path(root) / d).resolve() not in out_dirs]
        for f in files:
            file_path = Path(root) / f
            if not file_path.is_file():
                continue

            suffix = file_path.suffix.lower()
            if suffix in SUPPORTED_EXTENSIONS:
                audio_files.append(file_path)
            elif suffix in IMAGE_EXTENSIONS or suffix in VIDEO_SUFFIXES:
                continue
            elif is_audio_by_content(file_path):
                audio_files.append(file_path)
    return audio_files


# ==========================================
# 封面處理函式
# ==========================================
def has_embedded_cover(audio_path: Path) -> bool:
    try:
        audio = MutagenFile(audio_path)
        if audio is not None:
            if hasattr(audio, 'pictures') and audio.pictures:
                return True
            if hasattr(audio, 'tags') and audio.tags:
                tags = audio.tags
                if any(str(k).startswith('APIC') for k in tags.keys()):
                    return True
                if 'covr' in tags and tags['covr']:
                    return True
    except Exception:
        pass
    return probe_has_image_stream(audio_path)


def extract_embedded_cover_bytes(audio_path: Path) -> bytes | None:
    try:
        audio = MutagenFile(audio_path)
        if audio is None:
            return None
        if hasattr(audio, 'pictures') and audio.pictures:
            return audio.pictures[0].data
        if hasattr(audio, 'tags') and audio.tags:
            for k, v in audio.tags.items():
                if str(k).startswith('APIC'):
                    return v.data
            if 'covr' in audio.tags and audio.tags['covr']:
                return bytes(audio.tags['covr'][0])
    except Exception:
        return None
    return None


def cover_extension_from_bytes(data: bytes) -> str:
    if not data:
        return 'jpg'
    if data.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if data.startswith(b'\x89PNG'):
        return 'png'
    if data.startswith(b'RIFF') and len(data) >= 12 and data[8:12] == b'WEBP':
        return 'webp'
    if data.startswith(b'BM'):
        return 'bmp'
    if data.startswith(b'II*\x00') or data.startswith(b'MM\x00*'):
        return 'tiff'
    if data.startswith(b'GIF8'):
        return 'gif'
    return 'jpg'


def mime_from_extension(ext: str) -> str:
    ext = ext.lstrip('.').lower()
    return {
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'webp': 'image/webp',
        'bmp': 'image/bmp',
        'tiff': 'image/tiff',
        'gif': 'image/gif',
    }.get(ext, 'image/jpeg')


def normalize_cover_to_jpeg(cover_bytes: bytes) -> bytes | None:
    """將非 JPEG 封面轉為 JPEG 位元組；若原本就是 JPEG 則直接回傳。"""
    if not cover_bytes:
        return None
    ext = cover_extension_from_bytes(cover_bytes)
    if ext == 'jpg':
        return cover_bytes

    src = None
    dst = None
    try:
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
            tmp.write(cover_bytes)
            src = Path(tmp.name)
        dst = Path(str(src) + '.jpg')

        subprocess.run(
            [
                str(FFMPEG_PATH), '-y',
                '-i', str(src),
                '-frames:v', '1',
                '-c:v', 'mjpeg',
                '-q:v', '2',
                str(dst),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        if dst.is_file() and dst.stat().st_size > 0:
            return dst.read_bytes()
        return None
    except Exception:
        return None
    finally:
        delete_if_exists(src)
        delete_if_exists(dst)


def find_cover_image_in_folder(folder: Path) -> Path | None:
    """優先尋找 cover/封面，其次依副檔名優先度排序（jpg/jpeg -> png -> webp -> ...）。"""
    ext_priority = {
        '.jpg': 0, '.jpeg': 0, '.png': 1, '.webp': 2,
        '.bmp': 3, '.tiff': 4, '.gif': 5,
    }
    candidates: list[Path] = []
    try:
        for p in folder.iterdir():
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS and p.stat().st_size > 0:
                candidates.append(p)
    except Exception:
        return None

    if not candidates:
        return None

    candidates.sort(key=lambda p: (
        0 if p.stem.lower() in {'cover', '封面', 'folder'} else 1,
        ext_priority.get(p.suffix.lower(), 9),
        p.name.lower(),
    ))
    return candidates[0]


def find_existing_cover(folder: Path) -> Path | None:
    for ext in ('jpg', 'jpeg', 'png', 'webp', 'bmp', 'tiff', 'gif'):
        p = folder / f"cover.{ext}"
        if p.is_file() and p.stat().st_size > 0:
            return p
    return None


def log_no_cover(audio_path: Path) -> None:
    key = str(audio_path)
    with NO_COVER_LOCK:
        if key in NO_COVER_SET:
            return
        NO_COVER_SET.add(key)
        try:
            NO_COVER_LIST.parent.mkdir(parents=True, exist_ok=True)
            with open(NO_COVER_LIST, 'a', encoding='utf-8') as f:
                f.write(key + '\n')
        except Exception as e:
            print(f"⚠️ 無法寫入 NoCover 清單：{e}")


# ==========================================
# 標籤解析與寫入函式
# ==========================================
def resolve_metadata_for_audio(audio_file: Path, relative_dir: Path) -> dict[str, str | None]:
    """
    從來源音訊檔讀取既有標籤，若欄位缺失則由資料夾結構與檔名解析補齊。
    """
    title = artist = album = album_artist = date = track_no = None

    try:
        if audio_file.suffix.lower() == '.wav':
            wav = WAVE(audio_file)
            if wav.tags:
                title = str(wav.tags.get('TIT2', ''))
                artist = str(wav.tags.get('TPE1', ''))
                album = str(wav.tags.get('TALB', ''))
                album_artist = str(wav.tags.get('TPE2', ''))
                date = str(wav.tags.get('TYER', wav.tags.get('TDRC', '')))
                track_no = str(wav.tags.get('TRCK', ''))
        else:
            mf = MutagenFile(audio_file, easy=True)
            if mf and mf.tags:
                title = (mf.tags.get('title') or [''])[0]
                artist = (mf.tags.get('artist') or [''])[0]
                album = (mf.tags.get('album') or [''])[0]
                album_artist = (mf.tags.get('albumartist') or [''])[0]
                date = (mf.tags.get('date') or [''])[0]
                track_no = (mf.tags.get('tracknumber') or [''])[0]
    except Exception:
        pass

    # 備援：mutagen 讀不到（如 WAV 的 RIFF INFO 標籤）時，改用 ffprobe 補欄位
    if not all([title, artist, album, album_artist, date, track_no]):
        ft = probe_format_tags(audio_file)
        if ft:
            title = title or ft.get('title')
            artist = artist or ft.get('artist')
            album = album or ft.get('album')
            album_artist = album_artist or ft.get('album_artist') or ft.get('albumartist')
            date = date or ft.get('date') or ft.get('year')
            track_no = track_no or ft.get('track') or ft.get('tracknumber')

    title = title.strip() if title else None
    artist = artist.strip() if artist else None
    album = album.strip() if album else None
    album_artist = album_artist.strip() if album_artist else None
    date = date.strip() if date else None
    track_no = track_no.strip() if track_no else None

    # 從路徑解析
    parsed_album_artist = parsed_artist = parsed_year = parsed_album = None
    parts = [p for p in relative_dir.parts if p not in ('', '.')]
    if len(parts) >= 2:
        parsed_album_artist = clean_directory_name(parts[-2])
        parent_parts = parts[-1].split(' - ')
        if len(parent_parts) == 3:
            parsed_artist, parsed_year, parsed_album = (clean_tag(x) for x in parent_parts)
        else:
            parsed_album = clean_directory_name(parts[-1])
    elif len(parts) == 1:
        parsed_album = clean_directory_name(parts[0])

    # 從檔名解析
    fn_parts = audio_file.stem.split(' - ')
    parsed_fn_artist = parsed_fn_title = None
    if len(fn_parts) >= 2:
        parsed_fn_artist = clean_tag(fn_parts[0])
        parsed_fn_title = clean_tag(' - '.join(fn_parts[1:]))
    else:
        m = re.match(r'^(\d+)[\s,.\-]*(.+)$', audio_file.stem)
        if m:
            track_no = track_no or str(int(m.group(1)))
            parsed_fn_title = clean_tag(m.group(2))
        else:
            parsed_fn_title = clean_tag(audio_file.stem)

    title = to_trad(title or parsed_fn_title or clean_tag(audio_file.stem))
    artist = to_trad(artist or parsed_fn_artist or parsed_artist or parsed_album_artist or "Unknown Artist")
    album = to_trad(album or parsed_album or "Unknown Album")
    album_artist = to_trad(album_artist or parsed_album_artist or artist)
    date = date or parsed_year

    norm_track = None
    if track_no:
        m = re.search(r'(\d+)', track_no)
        if m:
            norm_track = str(int(m.group(1))).zfill(2)

    return {
        'title': title,
        'artist': artist,
        'album': album,
        'albumartist': album_artist,
        'date': date,
        'tracknumber': norm_track,
    }


def write_wav_tags(wav_path: Path, track_no: str, title: str, artist: str) -> bool:
    try:
        audio = WAVE(wav_path)
        if audio.tags is None:
            audio.add_tags()
        audio.tags.add(TRCK(encoding=3, text=track_no))
        audio.tags.add(TIT2(encoding=3, text=to_trad(title)))
        audio.tags.add(TPE1(encoding=3, text=to_trad(artist)))
        audio.save()
        return True
    except Exception as e:
        print(f"❌ WAV Tag 寫入失敗: {wav_path.name} | {e}")
        return False


def resolve_wav_tags_from_flac(flac_file: Path, relative_dir: Path) -> tuple[str, str, str]:
    """
    決定 FLAC -> WAV 要寫入的 (track_no, title, artist)。
    優先採用來源 FLAC 既有標籤（只讀取、不修改來源檔），缺失時才由檔名/資料夾推測。
    """
    parts = [p for p in relative_dir.parts if p not in ('', '.')]
    artist = clean_directory_name(parts[-1]) if parts else clean_directory_name(flac_file.parent.name)
    track_no, title = parse_flac_filename(flac_file.name)
    if not track_no or not title:
        track_no = "0"
        title = flac_file.stem

    try:
        tags = FLAC(flac_file).tags
        if tags:
            t_title = (tags.get('title') or [''])[0].strip()
            t_artist = (tags.get('artist') or [''])[0].strip()
            t_track = (tags.get('tracknumber') or [''])[0].strip()
            if t_title:
                title = t_title
            if t_artist:
                artist = t_artist
            m = re.search(r'(\d+)', t_track)
            if m:
                track_no = str(int(m.group(1)))
    except Exception:
        pass

    return track_no, title, artist


def get_folder_cover(folder: Path) -> tuple[bytes, str, str] | None:
    """
    取得資料夾封面 (bytes, 副檔名, 檔名)，非 JPEG 會轉為 JPEG。
    以資料夾為單位快取，避免同一張封面對每首歌重複讀取與呼叫 ffmpeg。
    """
    key = str(folder)
    with COVER_CACHE_LOCK:
        if key in COVER_CACHE:
            return COVER_CACHE[key]

        result = None
        cover_path = find_cover_image_in_folder(folder)
        if cover_path is not None:
            try:
                raw = cover_path.read_bytes()
                jpeg = normalize_cover_to_jpeg(raw)
                final = jpeg if jpeg else raw
                ext = 'jpg' if jpeg else cover_extension_from_bytes(raw)
                result = (final, ext, cover_path.name)
            except Exception:
                result = None

        COVER_CACHE[key] = result
        return result


def write_flac_metadata_and_cover(
    flac_file: Path,
    source_file: Path,
    relative_dir: Path,
) -> tuple[bool, str]:
    """
    寫入 FLAC 標籤並嵌入封面（優先來源資料夾圖片，其次來源檔內嵌封面，並嘗試轉 JPEG）。
    回傳 (是否成功, 封面狀態註記)。
    """
    cover_note = ""
    try:
        meta = resolve_metadata_for_audio(source_file, relative_dir)
        audio = FLAC(flac_file)
        audio['title'] = [meta['title']]
        audio['artist'] = [meta['artist']]
        audio['album'] = [meta['album']]
        audio['albumartist'] = [meta['albumartist']]
        if meta['date']:
            audio['date'] = [meta['date']]
        if meta['tracknumber']:
            audio['tracknumber'] = [meta['tracknumber']]

        if EMBED_COVER and not audio.pictures:
            final_bytes: bytes | None = None
            ext = 'jpg'

            cover = get_folder_cover(source_file.parent)
            if cover is not None:
                final_bytes, ext, name = cover
                cover_note = f" [封面←{name}]"
            else:
                raw = extract_embedded_cover_bytes(source_file)
                if raw:
                    jpeg = normalize_cover_to_jpeg(raw)
                    final_bytes = jpeg if jpeg else raw
                    ext = 'jpg' if jpeg else cover_extension_from_bytes(raw)
                    cover_note = " [內嵌封面已提取注入]"

            if final_bytes:
                pic = Picture()
                pic.type = 3  # Front cover
                pic.mime = mime_from_extension(ext)
                pic.desc = 'Cover (front)'
                pic.data = final_bytes
                audio.add_picture(pic)

        audio.save()
        return True, cover_note
    except Exception as e:
        print(f"⚠️ 無法為 FLAC 檔案寫入標籤/封面：{flac_file.name} | {e}")
        return False, ""


# ==========================================
# 轉檔函式
# ==========================================
def _stderr_tail(data: bytes | None, lines: int = 2) -> str:
    if not data:
        return ""
    text = data.decode('utf-8', errors='replace').strip().splitlines()
    return ' | '.join(l.strip() for l in text[-lines:] if l.strip())


def convert_to_flac(audio_path: Path, output_file: Path) -> tuple[bool, bool, str]:
    """
    將音訊轉為 FLAC（僅映射音訊軌，避免異常內嵌圖片串流導致失敗）。
    聲道數 > 8（FLAC 上限）時才降混為立體聲；聲道數未知時先原樣轉檔，失敗再降混重試。
    回傳 (是否成功, 是否經過降混, 失敗時的 ffmpeg 錯誤摘要)。
    """
    if not audio_path.is_file() or output_file is None:
        return False, False, "來源不存在"

    delete_if_exists(output_file)

    base_cmd = [
        str(FFMPEG_PATH), '-y',
        '-i', str(audio_path),
        '-map', '0:a',
        '-c:a', 'flac',
        '-compression_level', '5',
    ]

    channels = probe_channels(audio_path)
    if channels is not None and channels > 8:
        attempts = [(['-ac', '2'], True)]
    elif channels is None:
        attempts = [([], False), (['-ac', '2'], True)]
    else:
        attempts = [([], False)]

    last_err = ""
    for extra_args, downmixed in attempts:
        try:
            res = subprocess.run(
                base_cmd + extra_args + [str(output_file)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            if res.returncode == 0 and output_file.is_file() and output_file.stat().st_size > 0:
                return True, downmixed, ""
            last_err = _stderr_tail(res.stderr)
        except Exception as e:
            last_err = str(e)
        delete_if_exists(output_file)

    return False, False, last_err


def convert_flac_to_wav(
    flac_path: Path,
    output_file: Path,
    artist: str,
    title: str,
    track_no: str,
) -> tuple[bool, str]:
    """FLAC -> 16-bit PCM WAV（不複製內嵌封面），並寫入 ID3 標籤。回傳 (是否成功, 錯誤摘要)。"""
    if not flac_path.is_file() or output_file is None:
        return False, "來源不存在"

    delete_if_exists(output_file)

    err = ""
    try:
        res = subprocess.run(
            [
                str(FFMPEG_PATH), '-y',
                '-i', str(flac_path),
                '-map', '0:a',
                '-vn',
                '-map_metadata', '0',
                '-c:a', 'pcm_s16le',
                str(output_file),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        if res.returncode == 0 and output_file.is_file() and output_file.stat().st_size > 0:
            return write_wav_tags(output_file, track_no, title, artist), ""
        err = _stderr_tail(res.stderr)
    except Exception as e:
        err = str(e)

    delete_if_exists(output_file)
    return False, err


# ==========================================
# 輸出路徑與衝突偵測
# ==========================================
def target_path_for(audio_file: Path) -> Path:
    """計算來源檔對應的輸出檔路徑（FLAC -> WAV 目錄；其他 -> FLAC 目錄）。"""
    rel = safe_relative_parent(audio_file, INPUT_DIR)
    name = safe_file_name(audio_file.stem)
    if audio_file.suffix.lower() == '.flac':
        return join_under(OUTPUT_WAV_DIR, rel) / f"{name}.wav"
    return join_under(OUTPUT_FLAC_DIR, rel) / f"{name}.flac"


def detect_collisions(files: list[Path]) -> int:
    """
    偵測多個來源檔對應到同一輸出檔（檔名截斷/清理、同名不同副檔名所致）。
    每組只放行排序第一個，其餘列入 COLLISIONS 並於處理時回報失敗，避免互相覆蓋。
    """
    COLLISIONS.clear()
    groups: dict[str, list[Path]] = {}
    for f in files:
        groups.setdefault(str(target_path_for(f)).lower(), []).append(f)

    for key, members in groups.items():
        if len(members) > 1:
            members.sort(key=lambda p: str(p).lower())
            for dup in members[1:]:
                COLLISIONS.add(str(dup))
    return len(COLLISIONS)


# ==========================================
# 核心單檔處理邏輯
# ==========================================
def process_file(audio_file: Path) -> str:
    relative_dir = safe_relative_parent(audio_file, INPUT_DIR)
    target = target_path_for(audio_file)

    if str(audio_file) in COLLISIONS:
        return f"❌ 輸出檔名衝突，已略過以免覆蓋：{audio_file.name} -> {target.name}"

    # ---- Dry-run 模式 ----
    if DRY_RUN:
        return f"🧵 DRY RUN: {audio_file.name} -> {target}"

    # ---- FLAC -> WAV ----
    if audio_file.suffix.lower() == '.flac':
        if audio_file.with_suffix('.wav').is_file():
            return f"⚠️ 跳過：源目錄已存在對應 WAV 檔案：{audio_file.name}"

        track_no, title, artist = resolve_wav_tags_from_flac(audio_file, relative_dir)
        wav_file = target
        output_dir = wav_file.parent

        if wav_file.is_file():
            if valid_output_file(wav_file):
                if REFRESH_TAGS:
                    write_wav_tags(wav_file, track_no, title, artist)
                if DELETE_SOURCE_FLAC:
                    delete_if_exists(audio_file)
                    return f"⚠️ 跳過已存在 (已刪除來源 FLAC)：{wav_file.relative_to(OUTPUT_WAV_DIR)}"
                return f"⚠️ 跳過已存在：{wav_file.relative_to(OUTPUT_WAV_DIR)}"
            delete_if_exists(wav_file)

        if not ensure_directory(output_dir):
            return f"❌ 建立輸出目錄失敗：{audio_file.name}"

        ok, err = convert_flac_to_wav(audio_file, wav_file, artist, title, track_no)
        if ok:
            if DELETE_SOURCE_FLAC:
                delete_if_exists(audio_file)
            return f"✅ FLAC 轉 WAV：{audio_file.name} ➡️ {wav_file.name}"
        return f"❌ FLAC 轉 WAV 失敗：{audio_file.name}" + (f" ({err})" if err else "")

    # ---- 非 FLAC -> FLAC ----
    if audio_file.with_suffix('.flac').is_file():
        return f"⚠️ 跳過：源目錄已存在對應 FLAC 檔案：{audio_file.name}"

    flac_file = target
    output_dir = flac_file.parent

    if flac_file.is_file():
        if valid_output_file(flac_file):
            if REFRESH_TAGS:
                write_flac_metadata_and_cover(flac_file, audio_file, relative_dir)
            return f"⚠️ 跳過已存在：{flac_file.relative_to(OUTPUT_FLAC_DIR)}"
        delete_if_exists(flac_file)

    if not ensure_directory(output_dir):
        return f"❌ 建立輸出目錄失敗：{audio_file.name}"

    converted, downmixed, err = convert_to_flac(audio_file, flac_file)
    if converted:
        _, cover_note = write_flac_metadata_and_cover(flac_file, audio_file, relative_dir)
        if EMBED_COVER and not has_embedded_cover(flac_file):
            log_no_cover(audio_file)
            cover_note = " [無封面→已記錄]"
        dm_note = " [降混 2ch]" if downmixed else ""
        return f"✅ 音訊轉 FLAC：{audio_file.name} ➡️ {flac_file.name}{dm_note}{cover_note}"

    return f"❌ 音訊轉 FLAC 失敗：{audio_file.name}" + (f" ({err})" if err else "")


# ==========================================
# 後處理函式
# ==========================================
def extract_cover_to_folder(output_flac_dir: Path) -> None:
    if not output_flac_dir.is_dir():
        print(f"⚠️ OUTPUT_FLAC_DIR 不存在：{output_flac_dir}")
        return

    print(f"\n📁 掃描 FLAC 輸出目錄提取封面：{output_flac_dir}\n")
    for subdir in output_flac_dir.rglob("*"):
        if not subdir.is_dir():
            continue
        if find_existing_cover(subdir) is not None:
            continue

        flac_files = sorted(subdir.glob("*.flac"), key=lambda p: p.name.lower())
        if not flac_files:
            continue

        for flac_path in flac_files:
            try:
                audio = FLAC(flac_path)
                if not audio.pictures:
                    continue
                data = audio.pictures[0].data
                jpeg_bytes = normalize_cover_to_jpeg(data)
                if jpeg_bytes:
                    cover_file = subdir / "cover.jpg"
                    cover_file.write_bytes(jpeg_bytes)
                else:
                    ext = cover_extension_from_bytes(data)
                    cover_file = subdir / f"cover.{ext}"
                    cover_file.write_bytes(data)
                print(f"✅ 已儲存封面至：{cover_file.relative_to(output_flac_dir)}")
                break
            except Exception as e:
                print(f"⚠️ 錯誤處理 {flac_path.name}：{e}")


def generate_file_listings(output_flac_dir: Path) -> None:
    if not output_flac_dir.is_dir():
        print("⚠️ OUTPUT_FLAC_DIR 不存在")
        return

    used_names: set[str] = set()
    for subdir in sorted(output_flac_dir.iterdir(), key=lambda p: p.name.lower()):
        if not subdir.is_dir():
            continue

        base_name = sanitize_directory_name(subdir.name)
        txt_name = base_name
        idx = 1
        while txt_name in used_names:
            idx += 1
            txt_name = f"{base_name}_{idx}"
        used_names.add(txt_name)

        txt_file = output_flac_dir / f"{txt_name}.txt"
        try:
            with open(txt_file, 'w', encoding='utf-8') as f:
                for child in sorted(subdir.iterdir(), key=lambda p: p.name.lower()):
                    if child.is_dir():
                        f.write(child.name.replace('\n', '\\n') + '\n')
        except Exception as e:
            print(f"⚠️ 無法寫入 {txt_file}：{e}")

    print("📝 子資料夾清單已建立完成。")


# ==========================================
# 驗證函式
# ==========================================
def verify_file(audio_file: Path) -> tuple[bool, str]:
    relative_dir = safe_relative_parent(audio_file, INPUT_DIR)
    target = target_path_for(audio_file)

    if str(audio_file) in COLLISIONS:
        return False, "輸出檔名衝突，未轉檔"

    if audio_file.suffix.lower() == '.flac':
        if audio_file.with_suffix('.wav').is_file():
            return True, "跳過：源目錄已存在對應 WAV 檔案"

        track_no, title, artist = resolve_wav_tags_from_flac(audio_file, relative_dir)

        wav_file = target
        if not valid_output_file(wav_file):
            return False, f"錯誤：遺失或損毀目標 WAV 檔案 '{wav_file.name}'"

        try:
            wav = WAVE(wav_file)
            w_title = str(wav.tags.get('TIT2', '')) if wav.tags else ''
            w_artist = str(wav.tags.get('TPE1', '')) if wav.tags else ''
            w_track = str(wav.tags.get('TRCK', '')) if wav.tags else ''

            mismatches = []
            if clean_tag(w_title) != clean_tag(title):
                mismatches.append(f"標題不符 (期望: '{title}', 實際: '{w_title}')")
            if clean_tag(w_artist) != clean_tag(artist):
                mismatches.append(f"演出者不符 (期望: '{artist}', 實際: '{w_artist}')")

            def _norm(t: str) -> str:
                m = re.search(r'(\d+)', str(t))
                return str(int(m.group(1))) if m else "0"

            if _norm(w_track) != _norm(track_no):
                mismatches.append(f"音軌不符 (期望: '{track_no}', 實際: '{w_track}')")

            if mismatches:
                return False, f"標籤不一致: {', '.join(mismatches)}"
            return True, "驗證成功 (WAV)"
        except Exception as e:
            return False, f"錯誤：讀取目標 WAV 失敗：{e}"

    # 非 FLAC -> FLAC 驗證
    if audio_file.with_suffix('.flac').is_file():
        return True, "跳過：源目錄已存在對應 FLAC 檔案"

    flac_file = target
    if not valid_output_file(flac_file):
        return False, f"錯誤：遺失或損毀目標 FLAC 檔案 '{flac_file.name}'"

    try:
        flac = FLAC(flac_file)
        expected = resolve_metadata_for_audio(audio_file, relative_dir)

        f_title = flac.get('title', [''])[0]
        f_artist = flac.get('artist', [''])[0]
        f_album = flac.get('album', [''])[0]
        f_track = flac.get('tracknumber', [''])[0]

        mismatches = []
        if clean_tag(f_title) != clean_tag(expected['title']):
            mismatches.append(f"標題不符 (期望: '{expected['title']}', 實際: '{f_title}')")
        if clean_tag(f_artist) != clean_tag(expected['artist']):
            mismatches.append(f"演出者不符 (期望: '{expected['artist']}', 實際: '{f_artist}')")
        if clean_tag(f_album) != clean_tag(expected['album']):
            mismatches.append(f"專輯不符 (期望: '{expected['album']}', 實際: '{f_album}')")

        if expected['tracknumber']:
            m = re.search(r'(\d+)', str(f_track))
            actual_track = str(int(m.group(1))).zfill(2) if m else "00"
            if actual_track != expected['tracknumber']:
                mismatches.append(f"音軌不符 (期望: '{expected['tracknumber']}', 實際: '{f_track}')")

        # 封面：來源資料夾有圖片、或來源檔本身有內嵌封面，輸出 FLAC 就應內嵌
        if EMBED_COVER and not flac.pictures:
            expects_cover = (
                find_cover_image_in_folder(audio_file.parent) is not None
                or extract_embedded_cover_bytes(audio_file) is not None
            )
            if expects_cover:
                mismatches.append("封面圖片未嵌入")

        if mismatches:
            return False, f"標籤或封面不一致: {', '.join(mismatches)}"
        return True, "驗證成功 (FLAC)"
    except Exception as e:
        return False, f"錯誤：讀取目標 FLAC 失敗：{e}"


def verify_all_files(files: list[Path], workers: int = 4) -> bool:
    print(f"\n🔍 開始驗證轉檔結果 (共 {len(files)} 個檔案)...")
    success_count = fail_count = skip_count = 0
    errors: list[str] = []

    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        results = list(executor.map(verify_file, files))  # 保持原始順序

    for audio_file, (ok, msg) in zip(files, results):
        if ok:
            if "跳過" in msg:
                skip_count += 1
                print(f"⚠️ {audio_file.name} -> {msg}")
            else:
                success_count += 1
                print(f"✅ {audio_file.name} -> {msg}")
        else:
            fail_count += 1
            print(f"❌ {audio_file.name} -> {msg}")
            errors.append(f"{audio_file.name}: {msg}")

    print("\n📊 驗證完成總結：")
    print(f"  成功驗證：{success_count} | 失敗：{fail_count} | 跳過：{skip_count}")
    if fail_count > 0:
        print(f"❌ 發現 {fail_count} 個驗證錯誤：")
        for err in errors:
            print(f"  - {err}")
        return False
    print("🎉 所有檔案驗證均成功，未發現任何錯誤。")
    return True


# ==========================================
# 主程式進入點
# ==========================================
def main() -> None:
    global INPUT_DIR, OUTPUT_FLAC_DIR, OUTPUT_WAV_DIR, NO_COVER_LIST
    global FFMPEG_PATH, FFPROBE_PATH, DRY_RUN, DELETE_SOURCE_FLAC, ENABLE_S2T
    global REFRESH_TAGS, EMBED_COVER

    parser = argparse.ArgumentParser(
        description='wav2flac_V7: 整合音訊雙向轉檔、標籤補完/簡轉繁、封面管理與驗證工具。'
    )
    parser.add_argument('--input', default=str(INPUT_DIR), help='來源音樂目錄')
    parser.add_argument('--output-flac', default=str(OUTPUT_FLAC_DIR), help='FLAC 輸出目錄')
    parser.add_argument('--output-wav', default=str(OUTPUT_WAV_DIR), help='WAV 輸出目錄')
    parser.add_argument('--no-cover-list', default=str(NO_COVER_LIST), help='無封面檔案紀錄清單路徑')
    parser.add_argument('--ffmpeg', default=str(FFMPEG_PATH), help='ffmpeg 執行檔路徑')
    parser.add_argument('--ffprobe', default=str(FFPROBE_PATH), help='ffprobe 執行檔路徑')
    parser.add_argument('--workers', type=int, default=None, help='平行工作執行緒數 (預設 min(CPU, 4))')
    parser.add_argument('--dry-run', action='store_true', help='僅掃描並顯示預計轉檔項目，不實際執行')
    parser.add_argument('--verify', action='store_true', help='獨立驗證模式（不進行轉檔）')
    parser.add_argument('--no-verify', action='store_true', help='轉檔後略過自動驗證')
    parser.add_argument('--delete-source-flac', action='store_true', help='FLAC 轉 WAV 成功後刪除來源 FLAC')
    parser.add_argument('--no-s2t', action='store_true', help='停用 OpenCC 簡體轉繁體')
    parser.add_argument('--refresh-tags', action='store_true', help='輸出檔已存在時，重寫標籤與封面（預設只跳過）')
    parser.add_argument('--no-embed-cover', action='store_true', help='不將封面嵌入 FLAC')

    args = parser.parse_args()

    INPUT_DIR = Path(args.input).resolve()
    OUTPUT_FLAC_DIR = Path(args.output_flac).resolve()
    OUTPUT_WAV_DIR = Path(args.output_wav).resolve()
    NO_COVER_LIST = Path(args.no_cover_list).resolve()
    FFMPEG_PATH = Path(args.ffmpeg)
    FFPROBE_PATH = Path(args.ffprobe)
    DRY_RUN = bool(args.dry_run)
    DELETE_SOURCE_FLAC = bool(args.delete_source_flac)
    ENABLE_S2T = not bool(args.no_s2t)
    REFRESH_TAGS = bool(args.refresh_tags)
    EMBED_COVER = not bool(args.no_embed_cover)

    if not FFMPEG_PATH.is_file():
        found = shutil.which('ffmpeg')
        if found:
            FFMPEG_PATH = Path(found)
    if not FFMPEG_PATH.is_file():
        print("❌ 找不到 ffmpeg")
        sys.exit(1)

    if not FFPROBE_PATH.is_file():
        found = shutil.which('ffprobe')
        if found:
            FFPROBE_PATH = Path(found)
    if not FFPROBE_PATH.is_file():
        print("❌ 找不到 ffprobe")
        sys.exit(1)

    if not INPUT_DIR.is_dir() or not os.access(INPUT_DIR, os.R_OK):
        print(f"❌ 輸入目錄不存在或無法讀取：{INPUT_DIR}")
        sys.exit(1)

    if is_under(INPUT_DIR, OUTPUT_FLAC_DIR) or is_under(INPUT_DIR, OUTPUT_WAV_DIR):
        print("❌ INPUT_DIR 不可位於輸出目錄之內，已中止。")
        sys.exit(1)

    if is_under(OUTPUT_FLAC_DIR, INPUT_DIR) or is_under(OUTPUT_WAV_DIR, INPUT_DIR):
        print("⚠️ 輸出目錄位於 INPUT_DIR 之內，掃描時將自動略過輸出目錄。")

    # 載入既有 NoCover 清單
    NO_COVER_SET.clear()
    if NO_COVER_LIST.is_file():
        try:
            for line in NO_COVER_LIST.read_text(encoding='utf-8', errors='ignore').splitlines():
                if line.strip():
                    NO_COVER_SET.add(line.strip())
        except Exception as e:
            print(f"⚠️ 讀取 NoCover 清單失敗：{e}")

    print(f"📂 掃描來源：{INPUT_DIR}")
    files = scan_audio_files(INPUT_DIR)
    if not files:
        print("🔍 來源目錄中未發現任何音頻文件。")
        return

    n_collide = detect_collisions(files)
    if n_collide:
        print(f"⚠️ 偵測到 {n_collide} 個輸出檔名衝突，這些檔案將被略過並計為失敗。")

    if args.verify:
        print("🔍 啟用獨立驗證模式，不進行轉檔...\n")
        ok = verify_all_files(files, workers=min(os.cpu_count() or 4, 4))
        sys.exit(0 if ok else 1)

    if not DRY_RUN:
        if not ensure_directory(OUTPUT_FLAC_DIR) or not ensure_directory(OUTPUT_WAV_DIR):
            sys.exit(1)

    cpu = os.cpu_count() or 4
    workers = min(cpu, 4) if args.workers is None else args.workers
    workers = max(1, min(workers, 16))

    print(f"🔍 共發現 {len(files)} 個音頻文件，啟動多執行緒轉換 (workers={workers})...")

    stats = {"converted": 0, "skipped": 0, "failed": 0, "dryrun": 0}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(process_file, f): f for f in files}
        for future in as_completed(futures):
            msg = future.result()
            print(msg)
            if msg.startswith("✅"):
                stats["converted"] += 1
            elif msg.startswith("⚠️"):
                stats["skipped"] += 1
            elif msg.startswith("❌"):
                stats["failed"] += 1
            elif msg.startswith("🧵"):
                stats["dryrun"] += 1

    print("\n🎉 所有轉換作業完成！")
    print(
        f"📊 統計結果：成功 {stats['converted']} | 失敗 {stats['failed']} | "
        f"跳過 {stats['skipped']} | Dry-run {stats['dryrun']}"
    )

    if not DRY_RUN:
        extract_cover_to_folder(OUTPUT_FLAC_DIR)
        generate_file_listings(OUTPUT_FLAC_DIR)

        if not args.no_verify:
            verify_ok = verify_all_files(files, workers=workers)
            if not verify_ok or stats["failed"] > 0:
                sys.exit(1)
        elif stats["failed"] > 0:
            sys.exit(1)


if __name__ == "__main__":
    main()
