# Steam Client Update Control

[English](README.md) · [MIT 许可证](LICENSE)

在 SteamOS、Bazzite 等 Linux 系统上，通过桌面快捷方式或命令行暂停、恢复 **Steam 客户端**更新。适用于原生安装的 Steam，请使用平时运行 Steam 的普通用户操作。

这个分支只管理当前用户 `steam.cfg` 中的两个更新选项。**不管理操作系统、BIOS、固件、Gamescope、游戏或 Decky 的更新**，不修改系统服务，也不请求管理员权限。

> **配置写入不等于锁定版本。** 工具会核对保存后的文件，但不能保证 Steam 一定遵守配置，也不能降级或撤销已下载的更新。暂停可能延迟安全修复，建议在兼容性问题解决后恢复更新。

## 只下载桌面快捷方式

需要 Python 3.8 及以上版本和 Zenity。请在桌面模式下操作，修改前先从 Steam 菜单**完全退出客户端**。

1. 下载本仓库的[单文件桌面启动器](https://raw.githubusercontent.com/RosenYin/Steam-Client-Update-Control/main/SteamClientUpdateControl.desktop)。请保存原始文件，不要保存 GitHub 网页。
2. 在文件管理器的属性中允许执行，或在下载目录运行 `chmod +x SteamClientUpdateControl.desktop`。可以直接打开，也可以复制到 `~/.local/share/applications/` 加入应用菜单。
3. 选择「查看配置状态」「暂停客户端更新」或「恢复客户端更新」，并核对结果中的路径。更改配置后，请重新启动 Steam，手动确认客户端更新是否已暂停或恢复。仅查看配置状态无需重启。
4. 如果不再需要暂停，请在删除快捷方式前先点「恢复客户端更新」。

快捷方式内嵌与命令行一致的 Python 代码，无需下载整个仓库，也不会释放临时可执行脚本。如果桌面环境禁止启动快捷方式，可下载整个仓库，运行下面的 GUI 脚本。旧的 `SteamOSUpdateControl.desktop` 是另一个程序，新版不会覆盖它，也不会改变其他工具之前设置的系统服务状态。

## 从仓库运行

脚本入口需要 Bash 和 Python 3，只有图形界面依赖 Zenity。在仓库目录中按需运行：

```bash
./steam-client-update-gui.sh

./steam-client-update-control.sh status   # 只读查看，省略参数也是查看
./steam-client-update-control.sh block    # 请求暂停更新
./steam-client-update-control.sh unblock  # 移除暂停配置，恢复更新
```

兼容旧版参数：`enable` 是**开启拦截**，等同于 `block`；`disable` 是**关闭拦截**，等同于 `unblock`。建议优先使用 `block` 和 `unblock`。操作成功返回 0；失败时向标准错误输出原因并返回非零值。「未设置暂停更新」是正常状态。

### 如何选择 Steam 目录

自动检查 `~/.local/share/Steam`、`~/.steam/steam`、`~/.steam/root` 和 `~/.steam/debian-installation`。指向同一目录的软链接只算一次。找不到安装目录时不会新建。如果有多个安装位置，或安装在其他路径，请手动指定应当存放 `steam.cfg` 的现有目录，**不要选 `steamapps` 游戏库**：

```bash
STEAM_DIR="$HOME/.local/share/Steam" ./steam-client-update-control.sh status
```

后续暂停或恢复时也要指定同一路径。GUI 脚本同样支持该变量。如果目录中只有 `Steam.cfg`，工具沿用该文件名；若同时有 `Steam.cfg` 和 `steam.cfg`，会停止操作，需先手动确认。

## 具体改动

暂停时只补齐以下两项中缺少的配置：

```ini
BootStrapperInhibitAll=enable
BootStrapperForceSelfUpdate=disable
```

恢复时仅移除匹配的配置行，包括旧版工具写入的相同配置。只有移除后没有任何其他内容，才会删除文件。其余设置、注释、原有换行和权限都会保留。先在同一目录暂存，再替换并回读核对。重复操作不会重复写入。

- **仅有部分暂停配置**：只检测到其中一项。暂停会补齐另一项，恢复会移除已有的匹配项。
- 遇到同名配置值冲突、配置文件本身为符号链接或硬链接、非文本内容等情况，不会直接覆盖。旧工具留下的 root 所有文件需要先核对内容，再另行处理权限。不要以 root 身份运行本工具。
- 如果 Steam 仍然更新，请确认目标路径和客户端是否完全重启，再查看 Steam 安装目录中的 `logs/bootstrap_log.txt`。版本号暂时没变不代表更新检查已停止。

## 开发与测试

请修改 `steam-client-update-control.py`，不要手工编辑桌面文件里的编码内容。以普通用户身份运行：

```bash
./build-desktop.sh
python3 test_update_control.py -v
desktop-file-validate SteamClientUpdateControl.desktop
```

构建脚本使用 GNU `base64`。测试使用临时用户目录和模拟 Zenity，检查内嵌代码与源码是否一致，不连接真实 Steam 客户端。

## 致谢与许可

本项目 Fork 自 [jdros15/SteamOS-Update-Control](https://github.com/jdros15/SteamOS-Update-Control)。原始脚本和构思来自 Discord 用户 `.crowland`，原项目参考了 [rwsteamos 指南](https://rentry.org/rwsteamos)。原作者版权声明和 MIT 许可全文见 [LICENSE](LICENSE)。本项目与 Valve 无隶属关系。
