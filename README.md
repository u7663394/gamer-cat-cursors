# 电竞猫 · Gamer Cat

戴着针织帽和游戏耳机的奶白猫变成了像素动态光标。全套有 18 种状态，每种四帧，提供 32、48、64、96 px 四档尺寸。

## 推荐安装方式 · 交给 Agent

**把本项目链接交给 Codex、Claude Code 或其他能操作你当前电脑的 Agent，让它自动安装并启用「电竞猫」。** Agent 可以识别系统版本，从 Releases 下载对应的安装包，并核对主题是否生效。

可以直接复制下面这句话。

```text
请帮我在这台电脑上安装并启用「电竞猫」光标。先检查系统版本，按对应平台说明安装，最后确认主题已生效。
https://github.com/u7663394/gamer-cat-cursors
```

**Recommended installation** · Give this repository URL to Codex, Claude Code, or another local agent and ask it to automatically install and apply Gamer Cat on this computer.

[下载安装包](https://github.com/u7663394/gamer-cat-cursors/releases/latest) · [手动安装与恢复](src/README.md)

![电竞猫的 18 种像素动态光标](preview.gif)

## 离线试玩

解压后用浏览器打开 `preview.html`。可以切换光标状态、尺寸、深浅背景和动画播放，并测试点击位置。

## 从源码构建

构建需要 Python 3.9 或更新版本、Pillow、X.Org 的 `xcursorgen`，以及 GIF 标题所用的中文字体。macOS 可使用系统自带的 Hiragino Sans GB。Linux 可使用 Noto Sans CJK 和 DejaVu Sans。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Pillow==11.3.0
python src/build.py
```

构建会输出三平台 ZIP、离线试玩页和 GIF 总览。图集、绘制提示词和导出脚本在 `src/`。

## 许可证

项目代码和仓库内的光标素材以 [MIT License](LICENSE) 开源。构建器沿用 [查特猫](https://github.com/u7663394/chat-cat-cursors) 的 MIT 许可代码。
