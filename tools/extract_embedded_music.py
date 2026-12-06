#!/usr/bin/env python3
"""
从音频文件中提取内嵌的歌词与专辑封面，输出为独立文件。

扫描 music-library/audio/ 下的音频，对每首：
  - 歌词 -> music-library/lyrics/<主名>.lrc
  - 封面 -> music-library/covers/<主名>.<图片扩展名>

<主名> 与音频文件主名一致，便于 build_music_manifest.py 按主名匹配。
默认不会修改原音频；如需清除内嵌数据，加 --strip（仍会先提取再清除）。
已存在对应输出时默认跳过，加 --force 可覆盖。

支持 mp3(ID3 USLT/SYLT/APIC)、m4a/mp4(©lyr/covr)、flac/ogg(LYRICS/UNSYNCEDLYRICS/picture)。
"""
import argparse
import base64
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "music-library"
AUDIO_DIR = LIB / "audio"
LYRICS_DIR = LIB / "lyrics"
COVERS_DIR = LIB / "covers"

AUDIO_EXT = {".mp3", ".m4a", ".m4b", ".alac", ".flac", ".ogg", ".opus", ".oga", ".wma", ".asf"}
MIME_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/bmp": ".bmp",
}


def try_import_mutagen():
    try:
        import mutagen  # noqa: F401
        return True
    except Exception:
        return False


def ms_to_lrc_time(ms):
    total = float(ms) / 1000.0
    mm = int(total // 60)
    ss = total - mm * 60
    return f"[{mm:02d}:{ss:05.2f}]"


def normalize_lyrics_text(text):
    """若已是 LRC（含 [mm:ss] 时间标签）则原样返回；否则原样返回。"""
    if text is None:
        return ""
    return text.strip()


def sylt_to_lrc(sylt):
    """把 ID3 SYLT（同步歌词）转成 LRC。sylt.text 为 [(time_ms, line), ...]。"""
    lines = []
    for item in sylt.text:
        try:
            time_ms, value = item
        except (TypeError, ValueError):
            continue
        prefix = ms_to_lrc_time(time_ms)
        for part in str(value).split("\n"):
            lines.append(f"{prefix}{part}")
    return "\n".join(lines)


def get_lyrics_and_cover(audio):
    """返回 (lyrics_text, (cover_bytes, cover_ext) 或 None)。"""
    lyrics = None
    cover = None

    # ---- mp3 / ID3 ----
    try:
        from mutagen.id3 import ID3, USLT, SYLT, APIC
        if isinstance(audio.tags, ID3):
            # 歌词：优先 USLT（非同步，常见且可能已是 LRC 文本）
            for frame in audio.tags.getall("USLT"):
                if frame and frame.text:
                    lyrics = normalize_lyrics_text(str(frame.text[0]) if isinstance(frame.text, list) else str(frame.text))
                    if lyrics:
                        break
            # 若没有 USLT，尝试 SYLT 同步歌词并转 LRC
            if not lyrics:
                for frame in audio.tags.getall("SYLT"):
                    if frame and getattr(frame, "text", None):
                        lyrics = sylt_to_lrc(frame)
                        if lyrics:
                            break
            # 封面：APIC
            for frame in audio.tags.getall("APIC"):
                if frame and getattr(frame, "data", None):
                    mime = (getattr(frame, "mime", "") or "").lower()
                    ext = MIME_EXT.get(mime, ".jpg")
                    cover = (bytes(frame.data), ext)
                    break
            return lyrics, cover
    except Exception:
        pass

    # ---- mp4 / m4a ----
    try:
        from mutagen.mp4 import MP4
        if isinstance(audio, MP4) and audio.tags:
            lyr = audio.tags.get("\xa9lyr")
            if lyr:
                val = lyr[0] if isinstance(lyr, list) else lyr
                lyrics = normalize_lyrics_text(str(val))
            covr = audio.tags.get("covr")
            if covr:
                first = covr[0]
                data = getattr(first, "data", None) or (bytes(first) if isinstance(first, (bytes, bytearray)) else None)
                if data:
                    fmt = getattr(first, "imageformat", None)
                    from mutagen.mp4 import MP4Cover
                    if fmt == MP4Cover.FORMAT_PNG:
                        ext = ".png"
                    elif fmt == MP4Cover.FORMAT_JPEG:
                        ext = ".jpg"
                    else:
                        ext = ".jpg"
                    cover = (bytes(data), ext)
            return lyrics, cover
    except Exception:
        pass

    # ---- FLAC ----
    try:
        from mutagen.flac import FLAC
        if isinstance(audio, FLAC):
            tags = audio.tags
            if tags:
                for key in ("LYRICS", "UNSYNCEDLYRICS", "SYNCEDLYRICS"):
                    if key in tags and tags[key]:
                        lyrics = normalize_lyrics_text(str(tags[key][0]))
                        if lyrics:
                            break
            if audio.pictures:
                pic = audio.pictures[0]
                mime = (getattr(pic, "mime", "") or "").lower()
                ext = MIME_EXT.get(mime, ".jpg")
                cover = (bytes(pic.data), ext)
            return lyrics, cover
    except Exception:
        pass

    # ---- OGG (Vorbis/Opus) ----
    try:
        from mutagen.flac import Picture
        tags = getattr(audio, "tags", None)
        if tags:
            for key in ("LYRICS", "UNSYNCEDLYRICS", "SYNCEDLYRICS"):
                if key in tags and tags[key]:
                    lyrics = normalize_lyrics_text(str(tags[key][0]))
                    if lyrics:
                        break
            if not lyrics:
                # 兼容小写键
                lower = {k.lower(): v for k, v in tags.items()}
                for key in ("lyrics", "unsyncedlyrics", "syncedlyrics"):
                    if key in lower and lower[key]:
                        lyrics = normalize_lyrics_text(str(lower[key][0]))
                        if lyrics:
                            break
            # 封面：metadata_block_picture（base64 编码的 FLAC Picture）
            mbp = tags.get("metadata_block_picture") or tags.get("METADATA_BLOCK_PICTURE")
            if mbp:
                try:
                    pic = Picture(base64.b64decode(mbp[0]))
                    mime = (getattr(pic, "mime", "") or "").lower()
                    ext = MIME_EXT.get(mime, ".jpg")
                    cover = (bytes(pic.data), ext)
                except Exception:
                    pass
            return lyrics, cover
    except Exception:
        pass

    return lyrics, cover


def strip_embedded(audio_path):
    """清除内嵌歌词与封面（仅 mp3/m4a/flac/ogg，尽力而为）。返回是否改动。"""
    changed = False
    try:
        import mutagen
        from mutagen.id3 import ID3, USLT, SYLT, APIC
        audio = mutagen.File(str(audio_path))
        if audio is None:
            return False
        if isinstance(audio.tags, ID3):
            for key in ("USLT", "SYLT", "APIC"):
                frames = audio.tags.getall(key)
                if frames:
                    audio.tags.delall(key)
                    changed = True
        elif audio.tags is not None and hasattr(audio.tags, "delall"):
            # vorbis comment
            for key in list(audio.tags.keys()):
                if key.lower() in ("lyrics", "unsyncedlyrics", "syncedlyrics", "metadata_block_picture"):
                    del audio.tags[key]
                    changed = True
            # flac pictures
            if hasattr(audio, "pictures") and audio.pictures:
                audio.clear_pictures()
                changed = True
        elif hasattr(audio, "tags") and audio.tags is not None:
            from mutagen.mp4 import MP4
            if isinstance(audio, MP4):
                if "\xa9lyr" in audio.tags:
                    del audio.tags["\xa9lyr"]
                    changed = True
                if "covr" in audio.tags:
                    del audio.tags["covr"]
                    changed = True
        if changed:
            audio.save()
        return changed
    except Exception as e:
        print(f"    清除内嵌数据失败：{e}")
        return False


def process_file(path, force=False, strip=False):
    try:
        import mutagen
        audio = mutagen.File(str(path))
    except Exception as e:
        print(f"  × 无法读取 {path.name}：{e}")
        return None
    if audio is None:
        print(f"  × 不支持的格式：{path.name}")
        return None

    stem = path.stem
    lyrics, cover = get_lyrics_and_cover(audio)

    lyric_path = LYRICS_DIR / f"{stem}.lrc"
    cover_path = None

    wrote_lyric = False
    wrote_cover = False

    if lyrics:
        if lyric_path.exists() and not force:
            print(f"  · 歌词已存在，跳过：{lyric_path.name}")
        else:
            LYRICS_DIR.mkdir(parents=True, exist_ok=True)
            lyric_path.write_text(lyrics + "\n", encoding="utf-8")
            wrote_lyric = True
            print(f"  ✓ 歌词 -> lyrics/{lyric_path.name}")
    else:
        print(f"  · 未检测到内嵌歌词：{path.name}")

    if cover:
        data, ext = cover
        cover_path = COVERS_DIR / f"{stem}{ext}"
        if cover_path.exists() and not force:
            print(f"  · 封面已存在，跳过：{cover_path.name}")
        else:
            COVERS_DIR.mkdir(parents=True, exist_ok=True)
            cover_path.write_bytes(data)
            wrote_cover = True
            print(f"  ✓ 封面 -> covers/{cover_path.name}")
    else:
        print(f"  · 未检测到内嵌封面：{path.name}")

    if strip and (wrote_lyric or wrote_cover):
        if strip_embedded(path):
            print(f"  ✓ 已清除 {path.name} 内嵌歌词/封面")
        else:
            print(f"  · {path.name} 无需清除或清除失败")

    return {"lyric": wrote_lyric, "cover": wrote_cover}


def main():
    parser = argparse.ArgumentParser(description="从音频中提取内嵌歌词与封面到 music-library/。")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的歌词/封面文件")
    parser.add_argument("--strip", action="store_true", help="提取后清除音频内嵌的歌词与封面")
    args = parser.parse_args()

    if not try_import_mutagen():
        print("缺少 mutagen，请先安装：python3 -m pip install --user mutagen")
        return 1

    if not AUDIO_DIR.is_dir():
        print(f"未找到目录：{AUDIO_DIR}")
        return 1

    files = [p for p in sorted(AUDIO_DIR.iterdir()) if p.is_file() and p.suffix.lower() in AUDIO_EXT and not p.name.startswith(".")]
    if not files:
        print(f"{AUDIO_DIR} 下没有可处理的音频文件。")
        return 0

    print(f"开始处理 {len(files)} 个文件……\n")
    counts = {"lyric": 0, "cover": 0}
    for f in files:
        print(f"[{f.name}]")
        r = process_file(f, force=args.force, strip=args.strip)
        if r:
            counts["lyric"] += int(r["lyric"])
            counts["cover"] += int(r["cover"])
        print()

    print(f"完成：新增歌词 {counts['lyric']} 个，封面 {counts['cover']} 个。")
    print("提示：运行 python3 tools/build_music_manifest.py 刷新播放清单。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
