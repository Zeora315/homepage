# 本地音乐文件

- **音频**（`.mp3` / `.flac` / `.m4a` / `.wav` / `.ogg`）与 **歌词**（`.lrc`）放在本目录
- **专辑封面**放在 `../img/`

## 添加新歌

1. 把音频和歌词放进本目录，封面放进 `../img/`（文件名建议统一为 `曲名 - 歌手`）。
2. 在 `../config.js` 的 `localMusic` 数组里追加一条：

```js
{
    name: '曲名',
    artist: '歌手',
    url: 'heo-music/music/曲名 - 歌手.mp3',
    cover: 'heo-music/img/曲名 - 歌手.jpg',
    lrc: 'heo-music/music/曲名 - 歌手.lrc'
}
```

3. 同步在站点根目录 `script.js` 的 `musicTracks` 数组里追加**顺序完全一致**的一条，
   否则首页与音乐页接力播放时曲目会错位。

> 音频文件体积较大，已在 `.gitignore` 中排除，不会提交到仓库；
> 歌词与封面会随仓库一起保存。
