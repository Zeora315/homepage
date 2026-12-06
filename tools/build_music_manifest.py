#!/usr/bin/env python3
"""
扫描 music-library/{audio,lyrics,covers} 三个目录，按文件主名匹配，
生成 music-library/manifest.json 供播放器自动加载。

用法：
    python3 tools/build_music_manifest.py

命名约定：同一首曲目的音频、歌词、封面使用相同主名，例如：
    audio/01-青花瓷.mp3
    lyrics/01-青花瓷.lrc
    covers/01-青花瓷.jpg
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "music-library"
AUDIO_DIR = LIB / "audio"
LYRICS_DIR = LIB / "lyrics"
COVERS_DIR = LIB / "covers"
OUT = LIB / "manifest.json"

AUDIO_EXT = {".mp3", ".m4a", ".flac", ".wav", ".ogg", ".aac", ".opus"}
LYRICS_EXT = {".lrc", ".txt"}
COVER_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


def collect(directory, exts):
    result = {}
    if not directory.is_dir():
        return result
    for p in sorted(directory.iterdir(), key=lambda x: x.name.lower()):
        if not p.is_file():
            continue
        if p.suffix.lower() not in exts:
            continue
        if p.name.startswith("."):
            continue
        result.setdefault(p.stem, []).append(p.name)
    return result


def main():
    audio = collect(AUDIO_DIR, AUDIO_EXT)
    lyrics = collect(LYRICS_DIR, LYRICS_EXT)
    covers = collect(COVERS_DIR, COVER_EXT)

    if not audio:
        print("music-library/audio 下没有音频文件，清单为空。")
        tracks = []
    else:
        tracks = []
        for stem in sorted(audio, key=lambda s: s.lower()):
            audio_name = audio[stem][0]
            lyric_name = lyrics.get(stem, [None])[0] if stem in lyrics else None
            cover_name = covers.get(stem, [None])[0] if stem in covers else None
            # 文件名按 "曲名 - 歌手" 约定时拆分显示；否则整体作为曲名
            if " - " in stem:
                title, artist = stem.split(" - ", 1)
            else:
                title, artist = stem, "本地音乐"
            track = {
                "name": title.strip(),
                "artist": artist.strip(),
                "url": f"music-library/audio/{audio_name}",
            }
            if cover_name:
                track["cover"] = f"music-library/covers/{cover_name}"
            if lyric_name:
                track["lrc"] = f"music-library/lyrics/{lyric_name}"
            tracks.append(track)

    data = {"tracks": tracks}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已生成 {OUT.relative_to(ROOT)}，共 {len(tracks)} 首。")
    for t in tracks:
        print(f"  - {t['name']}  ({t.get('cover','无封面')} / {t.get('lrc','无歌词')})")


if __name__ == "__main__":
    sys.exit(main())
