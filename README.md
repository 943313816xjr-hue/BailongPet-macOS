# 小白龙 · BailongPet for macOS

在 Apple Silicon Mac 上运行白龙桌宠。支持 Metal 光流补帧、原生液态玻璃、跨桌面显示和可选登录常驻。

**原作与素材出处**　感谢 [jingh12312-rgb](https://github.com/jingh12312-rgb) 发布 [GPT 白龙娘动态桌宠](https://github.com/jingh12312-rgb/bailong-desktop-pet)。本项目由 [943313816xjr-hue](https://github.com/943313816xjr-hue) 维护，基于原作 [v0.5.1](https://github.com/jingh12312-rgb/bailong-desktop-pet/releases/tag/v0.5.1) 的非官方 macOS 增强包，独立于原作者和 OpenAI。

[下载 v1.0.0 增强包](https://github.com/943313816xjr-hue/BailongPet-macOS/releases/download/v1.0.0/BailongPet-macOS-v1.0.0.zip)　·　[版本与校验文件](https://github.com/943313816xjr-hue/BailongPet-macOS/releases/tag/v1.0.0)　·　[来源和使用边界](CREDITS.md)

> ZIP 提供增强代码和本地构建工具。上游没有为源码指定开源许可，也没有另行授权分发角色素材。脚本从原作者的 GitHub Releases 取回文件，在你的 Mac 上生成应用。仓库和下载包均不附带原作源码、角色动画、音效或成品 App。

## 快速开始

需要 **Apple Silicon、macOS 26 或更高版本、Apple 命令行工具** 和网络。首次构建建议预留 8 GB 可用空间，接通电源。使用普通桌宠无需登录 Codex。

1. 下载 ZIP 并解压。若尚未安装 Apple 命令行工具，先在终端运行 `xcode-select --install`，等待安装完成。
2. 进入解压后的文件夹，双击 `Build.command`。也可以在终端输入 `cd ` 并把文件夹拖进终端，回车后运行 `bash Build.command`。
3. 看到“构建完成”后，把 `dist/BailongPet.app` 移到个人应用程序文件夹 `~/Applications/`。如果目录不存在，可以先创建。
4. 打开应用，等待动画预加载完成。启动时只显示桌宠。右键小白龙可打开对话、历史、动画和显示选项。

脚本会校验原作两个 ZIP 的 SHA-256，仅从 Windows 包中提取动画和清单。它会准备隔离的 Python 3.12 环境、编译 Metal 模块、计算光流、检查动画并为本地应用临时签名。无需运行 Windows 程序，也无需管理员权限。首次构建会下载数百 MB 的依赖和素材。若已存在构建产物，脚本会提示先移走旧版。

## 哪些功能来自原作，哪些是这次改动

原作提供角色、35 段透明动画、拖动和吸边、自移动、互动菜单、Codex 对话与额度、任务同步，以及早期 macOS 适配。我们在这些功能上做了以下调整。

| 模块 | 增强内容 |
| --- | --- |
| 动画播放 | 用 Metal 与 CADisplayLink 对齐屏幕刷新，双向光流估算中间画面。支持在右键菜单切换「120 帧光流补帧」。 |
| 轮廓与循环 | 处理透明边缘杂色。修复两段常规待机约 0.42 秒和 2.50 秒处的周期性斑点，并针对额外待机动作过滤短暂孤立点。 |
| 液态玻璃 | 使用 macOS 原生 NSGlassEffectView 显示消息、任务进度和额度气泡、对话框，以及历史窗口的侧栏、正文和输入区。 |
| 窗口行为 | 修复互斥的 Spaces 标记，避免切换应用时桌宠消失。默认关闭全屏自动隐藏，仍可手动调整。 |
| 本机集成 | 补充 ChatGPT.app 内嵌 Codex CLI 路径，提供可选的独立登录常驻脚本。异常退出可重启，正常退出不会立即拉起。 |
| 构建和检查 | 本地整合解码器、透明动画和光流，检查 35 段动画、4,426 个原始帧以及本地签名。 |

原始动画为 24 或 30 FPS。120 FPS 是补帧后的呈现目标，实际表现取决于显示器、系统调度与负载。快速转向可能出现局部形变。更在意续航时可关闭补帧。

### 历史对话预览

![液态玻璃历史对话窗口，左侧会话列表、右侧消息区、下方输入框](docs/history.png)

上图使用测试消息和彩色背景。实际透色受桌面背景和系统辅助功能设置影响。

## 使用、更新和移除

- **对话**　右键 → 打开对话模式，按 ⌘ Return 发送。右键 → 查看历史对话。关闭窗口后草稿在当前进程中保留。
- **常驻**　安装到 `~/Applications/` 后，先正常退出桌宠，再在增强包目录运行 `python3 tools/resident.py enable`。检查状态用 `status`，关闭用 `disable`。不要同时开启另一套自启动。关闭常驻前请保存草稿并等待任务结束。
- **隐私**　Codex 功能使用本机账号和工作目录。上游的桌面同步会读取本机 Codex 会话状态及部分消息，并可将任务进度保存到历史记录。聊天和任务可能向你配置的服务发送内容。不要公开 `~/Library/Application Support/BailongPet/`，也不要上传含真实消息的截图。
- **更新**　先备份上述数据目录，结束任务、停用常驻、退出旧版，再替换应用并按需重新启用。构建工具不会自动覆盖个人应用目录。
- **卸载**　停用常驻并退出后移除 App。聊天记录默认保留。构建成功后可清理增强包中的 `.cache/` 下载缓存。

[构建细节、验证和常见问题](docs/BUILD.md)　·　[改动记录](CHANGELOG.md)
