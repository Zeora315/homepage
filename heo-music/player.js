/*
 * Zeora 站点内置本地音乐播放器
 * 基于 HeoMusic (https://github.com/zhheo/HeoMusic) 的本地化实现，底层使用 APlayer。
 * 仅读取本站 heo-music/config.js 中的本地歌单，不请求 Meting API / PHP / 任何外部音乐服务。
 */
(function () {
    'use strict';

    var container = document.getElementById('heoMusic-page');
    if (!container) return;

    function showError(message) {
        container.innerHTML = '<div class="music-fallback">' + message + '</div>';
    }

    if (typeof window.APlayer !== 'function') {
        showError('播放器脚本未加载，请确认通过本地服务器访问该页面。');
        return;
    }
    if (typeof localMusic === 'undefined' || !Array.isArray(localMusic) || localMusic.length === 0) {
        showError('未找到本地歌单，请在 heo-music/config.js 中配置 localMusic。');
        return;
    }

    // 与 README 中的 localMusic 字段保持一致：name / artist / url / cover / lrc
    var audios = localMusic.map(function (item) {
        return {
            name: item.name || '未命名曲目',
            artist: item.artist || '未知艺术家',
            url: item.url,
            cover: item.cover || 'heo-music/img/icon.webp',
            lrc: item.lrc || ''
        };
    });

    // 这份 APlayer 是 HeoMusic 修改版，切歌和歌词更新时会调用 heo.scrollLyric()。
    // 这里按原项目逻辑实现歌词自动跟随，并在用户手动滚动时临时让位。
    var isScrolling = false;
    var scrollTimer = null;
    var animationFrameId = null;

    function scrollLyricToTop() {
        var lrc = document.querySelector('.aplayer-lrc');
        if (lrc) lrc.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function scrollLyric() {
        if (isScrolling) return;
        var lrcContent = document.querySelector('.aplayer-lrc');
        var currentLyric = document.querySelector('.aplayer-lrc-current');
        if (!lrcContent || !currentLyric) return;

        var startScrollTop = lrcContent.scrollTop;
        // 让当前 lyrics 落在歌词区约 30% 的位置
        var targetScrollTop = currentLyric.offsetTop - (window.innerHeight - 150) * 0.3;
        var distance = targetScrollTop - startScrollTop;
        var duration = 600;
        var startTime = null;

        function easeOutQuad(t) { return t * (2 - t); }

        function animateScroll(now) {
            if (isScrolling) { animationFrameId = null; return; }
            if (startTime === null) startTime = now;
            var elapsed = now - startTime;
            var progress = Math.min(elapsed / duration, 1);
            var eased = window.innerWidth < 768 ? progress : easeOutQuad(progress);
            lrcContent.scrollTop = startScrollTop + distance * eased;
            if (elapsed < duration) animationFrameId = requestAnimationFrame(animateScroll);
            else animationFrameId = null;
        }

        if (animationFrameId !== null) cancelAnimationFrame(animationFrameId);
        animationFrameId = requestAnimationFrame(animateScroll);
    }

    function handleScrollOrTouch(event, isTouchEvent) {
        var node = event.target;
        var inPlayerArea = false;
        while (node && node !== document) {
            if (node.classList) {
                if (isTouchEvent) {
                    if (node.classList.contains('aplayer-body') || node.classList.contains('aplayer-lrc')) {
                        inPlayerArea = true;
                        break;
                    }
                } else if (node.classList.contains('aplayer-body')) {
                    inPlayerArea = true;
                    break;
                }
            }
            node = node.parentNode;
        }
        if (!inPlayerArea) return;

        if (animationFrameId !== null) {
            cancelAnimationFrame(animationFrameId);
            animationFrameId = null;
        }
        isScrolling = true;
        if (scrollTimer !== null) clearTimeout(scrollTimer);
        scrollTimer = setTimeout(function () {
            isScrolling = false;
            scrollLyric();
        }, isTouchEvent ? 4500 : 4000);
    }

    document.addEventListener('wheel', function (event) { handleScrollOrTouch(event, false); }, { passive: true });
    document.addEventListener('touchmove', function (event) { handleScrollOrTouch(event, true); }, { passive: true });

    window.heo = {
        scrollLyricToTop: scrollLyricToTop,
        scrollLyric: scrollLyric,
        addLyricClickEvent: function () {},
        updateThemeColorWithImage: function () {}
    };

    var ap = new APlayer({
        container: container,
        lrcType: 3,
        audio: audios,
        theme: '#f0a44b',
        listFolded: window.innerWidth < 768,
        autoplay: false
    });

    container.classList.add('localMusic');

    // 与首页简易播放器共享进度：回到首页或进入本页时从同一首、同一时间继续
    var STATE_KEY = 'zeora-music-state';
    function readSharedState() {
        try { return JSON.parse(sessionStorage.getItem(STATE_KEY) || 'null'); } catch (error) { return null; }
    }
    function saveSharedState(index, time, playing) {
        try {
            sessionStorage.setItem(STATE_KEY, JSON.stringify({
                index: index,
                time: Number(time) || 0,
                playing: !!playing,
                updatedAt: Date.now()
            }));
        } catch (error) { /* sessionStorage 不可用时静默降级 */ }
    }

    var stateSavePaused = true;
    var savedState = readSharedState();
    var targetIndex = savedState && Number.isInteger(savedState.index) && savedState.index >= 0 && savedState.index < audios.length
        ? savedState.index : 0;
    var targetTime = savedState ? Number(savedState.time) || 0 : 0;
    var resumePlayback = Boolean(savedState && savedState.playing);

    if (targetIndex !== ap.list.index) ap.list.switch(targetIndex);

    function restoreAndResume() {
        if (!stateSavePaused) return;
        if (targetTime > 0 && typeof ap.seek === 'function') {
            try { ap.seek(targetTime); } catch (error) { /* 音频尚未就绪时忽略 */ }
        }
        stateSavePaused = false;
        if (resumePlayback) ap.play();
        saveSharedState(ap.list.index, targetTime, resumePlayback);
    }

    if (ap.audio && ap.audio.readyState >= 1) restoreAndResume();
    else ap.on('loadeddata', restoreAndResume);
    window.setTimeout(restoreAndResume, 8000);

    ap.on('timeupdate', function () {
        if (stateSavePaused) return;
        saveSharedState(ap.list.index, ap.audio ? ap.audio.currentTime : 0, !ap.paused);
    });
    ap.on('play', function () { if (!stateSavePaused) saveSharedState(ap.list.index, ap.audio ? ap.audio.currentTime : 0, true); });
    ap.on('pause', function () { if (!stateSavePaused) saveSharedState(ap.list.index, ap.audio ? ap.audio.currentTime : 0, false); });
    ap.on('listswitch', function (event) {
        if (!stateSavePaused) saveSharedState(event.index, 0, !ap.paused);
    });
    window.addEventListener('pagehide', function () {
        saveSharedState(ap.list.index, ap.audio ? ap.audio.currentTime : 0, !ap.paused);
    });

    // 自动加载 music-library/manifest.json：把用户放进 music-library 的曲目追加进歌单。
    // 清单由 tools/build_music_manifest.py 扫描 audio/lyrics/covers 三个目录生成。
    function loadLibraryManifest() {
        fetch('music-library/manifest.json', { cache: 'no-cache' })
            .then(function (res) { return res.ok ? res.json() : null; })
            .then(function (data) {
                if (!data || !Array.isArray(data.tracks) || data.tracks.length === 0) return;
                var extra = data.tracks
                    .filter(function (t) { return t && t.url; })
                    .map(function (t) {
                        return {
                            name: t.name || '未命名曲目',
                            artist: t.artist || '本地音乐',
                            url: t.url,
                            cover: t.cover || 'heo-music/img/icon.webp',
                            lrc: t.lrc || ''
                        };
                    });
                if (extra.length === 0) return;
                try {
                    ap.list.add(extra);
                } catch (error) { /* APlayer 不支持 add 时静默忽略 */ }
            })
            .catch(function () { /* 清单缺失或读取失败时静默降级 */ });
    }
    loadLibraryManifest();

    // 点击歌词跳转到对应时间
    document.querySelector('.aplayer-lrc-contents')?.addEventListener('click', function (event) {
        var target = event.target;
        if (target.tagName.toLowerCase() !== 'p') return;
        var lyrics = this.getElementsByTagName('p');
        for (var i = 0; i < lyrics.length; i += 1) {
            if (lyrics[i] !== target) continue;
            var line = ap.lrc && ap.lrc.current && ap.lrc.current[i];
            if (line && typeof line[0] === 'number') {
                ap.seek(line[0]);
                if (ap.paused) ap.play();
            }
            break;
        }
    });

    // 键盘操作：空格播放/暂停，左右切歌，上下调节音量
    document.addEventListener('keydown', function (event) {
        var tag = (event.target.tagName || '').toLowerCase();
        if (tag === 'input' || tag === 'textarea' || tag === 'select' || event.target.isContentEditable) return;

        if (event.code === 'Space') {
            event.preventDefault();
            ap.toggle();
        } else if (event.keyCode === 39) {
            event.preventDefault();
            ap.skipForward();
        } else if (event.keyCode === 37) {
            event.preventDefault();
            ap.skipBack();
        } else if (event.keyCode === 38 || event.keyCode === 40) {
            event.preventDefault();
            var current = typeof ap.volume === 'function' ? ap.volume() : 0.8;
            if (typeof current !== 'number') current = 0.8;
            var next = Math.max(0, Math.min(1, current + (event.keyCode === 38 ? 0.1 : -0.1)));
            ap.volume(next, true);
        }
    });

    // 响应式歌单
    window.addEventListener('resize', function () {
        if (window.innerWidth > 768) ap.list.show();
        else ap.list.hide();
    });

    // 系统媒体控制中心
    if ('mediaSession' in navigator) {
        function setMetadata() {
            var audio = ap.list.audios[ap.list.index];
            if (!audio) return;
            navigator.mediaSession.metadata = new MediaMetadata({
                title: audio.name,
                artist: audio.artist,
                album: 'Zeora 本地音乐',
                artwork: [
                    { src: audio.cover, sizes: '96x96', type: 'image/webp' },
                    { src: audio.cover, sizes: '192x192', type: 'image/webp' },
                    { src: audio.cover, sizes: '512x512', type: 'image/webp' }
                ]
            });
        }
        navigator.mediaSession.setActionHandler('play', function () { ap.play(); });
        navigator.mediaSession.setActionHandler('pause', function () { ap.pause(); });
        navigator.mediaSession.setActionHandler('previoustrack', function () { ap.skipBack(); });
        navigator.mediaSession.setActionHandler('nexttrack', function () { ap.skipForward(); });
        ap.on('loadeddata', setMetadata);
        ap.on('play', function () {
            navigator.mediaSession.playbackState = 'playing';
            setMetadata();
        });
        ap.on('pause', function () {
            navigator.mediaSession.playbackState = 'paused';
        });
    }
})();
