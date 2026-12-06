# 音乐素材库

把你想加入播放器的音乐放在这里，按三个子目录分类：

```
music-library/
├── audio/     音频文件（mp3 / m4a / flac / wav / ogg）
├── lyrics/    歌词（.lrc）
└── covers/    专辑封面（jpg / png / webp）
```

## 命名约定

同一首曲目的音频、歌词、封面使用**相同主名**，便于自动匹配：

| 类型 | 路径 |
|------|------|
| 音频 | `audio/01-青花瓷.mp3` |
| 歌词 | `lyrics/01-青花瓷.lrc` |
| 封面 | `covers/01-青花瓷.jpg` |

文件名里的空格和中文都可以；扩展名不限定（音频按扩展名识别）。
没有歌词或封面也没关系，播放器会自动回退到默认封面、不显示歌词。

## 加入播放器的方式

放好文件后，在仓库根目录运行：

```bash
python3 tools/build_music_manifest.py
```

它会扫描三个目录、按主名匹配，生成 `music-library/manifest.json`。
播放器（`heo-music/player.js`）启动时会自动读取该清单并合并进歌单，
无需手动编辑 `heo-music/config.js`。

> 想固定顺序时，可在文件名前加数字前缀（如 `01-`、`02-`），脚本会按名称排序。
