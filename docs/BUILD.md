# 构建与验证

## 环境

建议在 Apple Silicon Mac 上使用 macOS 26 和对应版本的 Xcode Command Line Tools。开发机为 M5 Pro、macOS 26.6.2、120 Hz 内屏。Intel、早期 macOS 以及多屏切换未覆盖。只在自己的 Mac 上构建和使用，生成的应用采用本机临时签名，未经开发者公证。

在增强包目录执行：

```bash
bash Build.command
```

应用位于 `dist/BailongPet.app`。初次打开会预加载 35 段动画，消耗一定内存。推荐放在用户的 Applications 文件夹。脚本不会替你修改登录项、安装系统级服务或重置聊天数据。

## 脚本做了什么

1. 从[原作者发布页](https://github.com/jingh12312-rgb/bailong-desktop-pet/releases/tag/v0.5.1)下载两个文件，摘要固定在 [build.py](../tools/build.py)。仅提取 Windows 包的素材清单和动画，忽略所有 EXE 和 DLL。
2. 在临时目录中按 [delta.json](../tools/delta.json) 合并变更。每条操作依次记录字符位置、删除长度和新增内容。以 UTF-8 和 LF 为基准，按位置倒序执行。合并前后均验证 SHA-256，版本不符时停止。
3. 使用已有的 uv 或下载校验过的 arm64 uv。创建独立的 Python 3.12 环境，依赖版本见 [runtime.txt](../runtime.txt) 和 [flow.txt](../flow.txt)。默认从经过校验的 imageio-ffmpeg wheel 提取 FFmpeg。构建依赖来源为 Python 包索引。
4. 编译 [Metal 播放器](../motion/Display.mm)、轮廓处理和循环修复模块。用 OpenCV DIS 估计双向光流，针对两段普通待机重算异常区间。只在构建时计算光流，播放时不需要安装 OpenCV。
5. [动画测试](../tests/check_frames.py)检查透明通道、帧数、光流数量和主待机轮廓。在临时目录构建 App，加入解码器与运动数据后执行本机签名，再复制到输出目录。构建期间无需登录任何账号。

## 验证记录

- 使用已校验的原作 ZIP、缓存的工具和依赖，从空的临时项目重新构建。检查 35 段共 4,426 帧，普通待机 192 帧均未检出分离斑块。新生成的 App 通过本地签名校验与独立副本的上游离线自检。
- 开发机上的增强版在两段普通待机循环中回读了 960 帧 GPU 输出。按透明度大于 15 的八连通区域计数，各帧只有一个主体。这个检查不能排除所有贴边噪点、局部变形或肉眼可见的运动异常。
- 开发机上预热后的部分采样达到 119–120 FPS，基于 Metal 呈现时间。系统节能、屏幕刷新率和其他负载都会影响结果。
- [历史窗口测试](../tests/check_history.py)使用模拟消息，检查侧栏、正文和输入区的位置、缩放和草稿保留。可在合并后的源码目录，用含运行依赖的 Python 运行此脚本。它不会读取真实聊天。
- 本次没有验证每一种 Codex 客户端及账号配置，也没有覆盖从全新系统、空网络缓存开始的所有下载路径。

## 常见问题

**网络中断或下载缓存校验失败**

重新运行脚本。也可手动下载原作者发布页的 `bailong-desktop-pet-v0.5.1-source.zip` 与 `bailong-desktop-pet-v0.5.1-windows-x64-webm.zip`，分别存为 `.cache/source.zip` 和 `.cache/assets.zip`。脚本仍会校验摘要。若出现版本不匹配，请勿绕过校验。

**脚本没有执行权限**

在解压目录运行 `bash Build.command`。若系统提示安全问题，请检查来源与 SHA-256，不要关闭 Gatekeeper。若想使用独立的本机解码器，运行 `bash Build.command --ffmpeg /完整路径/ffmpeg`。它必须是独立 arm64 可执行文件并包含 libvpx-vp9。

**已有构建或磁盘空间不足**

指定其他输出目录，例如 `bash Build.command --out ./dist-new`。缓存目录可用 `--cache` 指定。建议将项目放在本机磁盘上，避免云同步过程中更改文件属性。

**想关闭补帧或桌宠常驻**

右键取消「120 帧光流补帧」。登录项由 `tools/resident.py` 独立管理，仅在用户主动启用时写入 `~/Library/LaunchAgents/local.bailongpet.resident.plist`。运行 `python3 tools/resident.py disable` 可移除该项，会同时结束由它启动的进程。手动退出后如需再次打开，可直接双击 App。
