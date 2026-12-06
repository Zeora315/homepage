# 放在这里的音频
把音乐文件（mp3 / m4a / flac / wav / ogg 等）放进本目录。

命名建议：`编号-曲目名.mp3`，例如 `01-青花瓷.mp3`。
封面和歌词按相同的主名放到 `../covers/` 与 `../lyrics/`，例如：
- `audio/01-青花瓷.mp3`
- `covers/01-青花瓷.jpg`
- `lyrics/01-青花瓷.lrc`

之后运行 `python3 tools/build_music_manifest.py` 会自动生成 `music-library/manifest.json`，
播放器会读取该清单并合并进歌单，无需手改 `heo-music/config.js`。
