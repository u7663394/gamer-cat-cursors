# 电竞猫像素动态光标

**推荐安装方式**

把项目链接交给 Codex、Claude Code 等能操作当前电脑的 Agent，请它自动安装并启用「电竞猫」。[电竞猫项目](https://github.com/u7663394/gamer-cat-cursors)

打开 `preview.html` 就能离线试玩。可以切换 32／48／64／96 px 和深浅背景，再点击试验区按钮核对点击位置。压缩包也附了 GIF 总览。

## Windows 10／11

每个尺寸包含 17 个 `.ani`，对应 Windows 的指针方案。完整解压后，在 `Windows` 文件夹打开 Windows PowerShell。

```powershell
.\Install-GamerCat.ps1 -Size 64
.\Install-GamerCat.ps1 -Restore
```

第一条安装，尺寸可换成 `32`、`48` 或 `96`。第二条在需要时恢复首次安装前的指针设置。脚本仅修改当前账户。也可以在 **鼠标属性 → 指针 → 浏览** 逐项选择所需尺寸的 `.ani`，然后将配置另存为方案。Windows 会按实际显示比例和系统指针大小设定加载光标，选择接近实际大小的档位可减少拉伸。

## macOS

1. 安装 [MaCursor](https://github.com/writronic/MaCursor/releases/latest)。
2. 在 MaCursor 中选择 **文件 → 转换主题…**，选中 `macOS` 中所需尺寸的 `.cape`，例如 `GamerCat-48px.cape`。
3. 选择 **添加到资源库**，再到 **指针主题** 选中 **Gamer Cat** 并点击 **应用**。

要在登录后自动恢复主题，可在 **设置 → 通用** 安装 MaCursor 的登录辅助工具。要切回默认指针，在 **指针主题** 页面点击 **恢复**。已经使用兼容版本 Mousecape 的用户也可以通过 **File → Import Cape…** 导入。

## Linux

在解压目录执行 `bash Linux/install.sh`，然后在桌面环境的光标设置选择 **Gamer Cat**。安装到 `${XDG_DATA_HOME:-$HOME/.local/share}/icons/Gamer-Cat`，主题包含 32／48／64／96 px。使用 GNOME 时，也可以用下面的命令应用。

```bash
gsettings set org.gnome.desktop.interface cursor-theme 'Gamer-Cat'
gsettings set org.gnome.desktop.interface cursor-size 48
```

移除主题前，先在桌面设置里切换到其他光标，再删除 `Gamer-Cat` 目录。
