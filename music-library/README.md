# 音乐素材库

把你想加入播放器的音乐放在这里，按三个子目录分类：

```
music-library/
├── audio/     音频文件（mp3 / m4a / flac / wav / ogg）
├── lyrics/    歌词（.lrc）—— 可由提取工具自动生成
└── covers/    专辑封面（jpg / png / webp）—— 可由提取工具自动生成
```

## 两种加歌方式

### 方式 A：音频里已内嵌歌词和封面（推荐）

直接把音频丢进 `audio/`，然后运行提取工具，它会自动把内嵌的歌词和封面拆出来：

```bash
python3 tools/extract_embedded_music.py
```

- 支持 mp3（ID3 USLT/SYLT 歌词、APIC 封面）、m4a/mp4（©lyr/covr）、flac/ogg（LYRICS/picture）。
- 默认**不会修改原音频**，只把歌词/封面复制成独立文件。
- 已存在对应歌词/封面时跳过；加 `--force` 覆盖，加 `--strip` 提取后清除音频内嵌数据。

### 方式 B：自己准备好歌词和封面

把 `.lrc` 放进 `lyrics/`，图片放进 `covers/`，主名与音频一致即可。

## 命名约定

同一首曲目的音频、歌词、封面使用**相同主名**，便于自动匹配：

| 类型 | 路径 |
|------|------|
| 音频 | `audio/心墙 - 林俊杰.mp3` |
| 歌词 | `lyrics/心墙 - 林俊杰.lrc` |
| 封面 | `covers/心墙 - 林俊杰.jpg` |

文件名里的空格和中文都可以；扩展名不限定（音频按扩展名识别）。
文件名写成 `曲名 - 歌手` 时，播放器会自动拆成曲名和歌手两栏显示。
没有歌词或封面也没关系，播放器会自动回退到默认封面、不显示歌词。

## 刷新播放清单

放好文件（并按上面方式准备好歌词/封面）后，运行：

```bash
python3 tools/build_music_manifest.py
```

它会扫描三个目录、按主名匹配，生成 `music-library/manifest.json`。
播放器（`heo-music/player.js`）启动时会自动读取该清单并合并进歌单，
无需手动编辑 `heo-music/config.js`。

> 完整流程：放音频 → `extract_embedded_music.py` → `build_music_manifest.py` → 刷新音乐页。
> 想固定顺序时，可在文件名前加数字前缀（如 `01-`、`02-`），脚本会按名称排序。
