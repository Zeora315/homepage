# Zeora Personal Homepage

一个简洁优雅的个人主页模板，采用 Apple 风格设计，支持响应式布局和深色/浅色模式切换。

## 特性

- 🎨 **Apple 风格设计** - 简洁现代的视觉风格
- 🌓 **深色/浅色模式** - 支持自动和手动主题切换
- 📱 **响应式布局** - 完美适配桌面端和移动端
- 🖼️ **图片轮播** -图片展示，支持手动切换
- ✨ **平滑动画** - 优雅的滚动显示和过渡效果
- 🔗 **社交链接** - 集成多种社交媒体联系方式

## 文件结构

```
homepage/
├── index.html          # 主页面
├── websites.html       # 网站入口页
├── gallery.html        # 相册页
├── music.html          # 本地音乐页（站点内置播放器）
├── heo-music/          # 站点内置播放器资源与歌单配置
├── style.css           # 样式文件
├── script.js           # 脚本文件
├── img/                # 图片资源
│   ├── zeora-logo-light.png
│   ├── zeora-logo-dark.png
│   └── theme-toggle-icon.svg
└── README.md           # 本文件
```

## 本地预览

```bash
# 使用 Python 启动本地服务器
python3 -m http.server 7891

# 然后在浏览器中访问
http://localhost:7891/

# 站点内置本地音乐页
http://localhost:7891/music.html
```

音乐页已完全本地化：不使用云端部署、PHP 或 Meting API，播放器代码、样式和配置都在本站。
`heo-music/config.js` 与首页播放器使用同一份 21 首曲目，两个页面通过 sessionStorage 接力播放进度。

### 添加歌曲

歌单统一写在 `heo-music/config.js` 的 `localMusic` 数组里，字段与 HeoMusic README 一致：

```js
{
    name: '心墙',                                  // 显示的曲名
    artist: '林俊杰',                              // 显示的歌手
    url: 'heo-music/music/心墙 - 林俊杰.mp3',       // 音频路径
    cover: 'heo-music/img/心墙 - 林俊杰.jpg',       // 封面路径
    lrc: 'heo-music/music/心墙 - 林俊杰.lrc'        // 歌词路径
}
```

本地文件放哪：
- 音频与歌词 → `heo-music/music/`
- 专辑封面 → `heo-music/img/`

> 首页播放器的歌单写在 `script.js` 的 `musicTracks` 数组里，
> **两处顺序必须完全一致**，否则接力播放时曲目会错位。
> 音频文件体积较大，已在 `.gitignore` 中排除；歌词与封面会入库。

## 自定义配置

### 修改个人信息
编辑 `index.html` 中的相关内容：
- 品牌名称和 Logo
- 社交账号链接
- 个人简介

网站入口、相册和音乐播放器已经拆分为独立页面，分别编辑 `websites.html`、`gallery.html` 和 `music.html`。

### 修改主题颜色
编辑 `style.css` 中的 CSS 变量：
```css
:root {
    --bg-color: #f5f5f7;
    --text-primary: #1d1d1f;
    --accent-blue: #0071e3;
    /* ... */
}
```

### 修改轮播图片
编辑 `index.html` 中的 Gallery 区域，替换图片 URL：
```html
<div class="swiper-slide">
    <img src="你的图片链接?w=300&h=450&fit=crop" alt="描述" />
</div>
```

## 许可证

MIT License
