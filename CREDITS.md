# 来源与致谢

## 原作

感谢 **[jingh12312-rgb](https://github.com/jingh12312-rgb)** 发布 [GPT 白龙娘动态桌宠](https://github.com/jingh12312-rgb/bailong-desktop-pet) 及构建说明。

- 上游版本为 [v0.5.1](https://github.com/jingh12312-rgb/bailong-desktop-pet/releases/tag/v0.5.1)，对应[源码快照 b102e73](https://github.com/jingh12312-rgb/bailong-desktop-pet/tree/b102e734f20bb50889af12df5778f1499109f41b)。
- 角色形象及 35 段透明动画来自原作者发布包。美术归属与使用范围以原作者和相应权利人的说明为准。参见[上游素材说明](https://github.com/jingh12312-rgb/bailong-desktop-pet/blob/b102e734f20bb50889af12df5778f1499109f41b/ASSETS.md)。
- 上游已有桌宠交互、拖动、吸边、聊天与历史、任务同步、额度读取及部分 macOS 支持。原作包中的音效说明及 Kenney 许可保留在下载的源码中。
- [上游 README](https://github.com/jingh12312-rgb/bailong-desktop-pet/blob/b102e734f20bb50889af12df5778f1499109f41b/README.md) 明确说明没有指定开源许可证。源码公开本身不授予任意使用或再分发的权利。

## 增强包

[943313816xjr-hue](https://github.com/943313816xjr-hue) 维护 macOS 适配、Metal 渲染、光流生成与待机修复、玻璃界面和本地构建流程。开发过程中使用了 OpenAI Codex。增强包与原作者、OpenAI 和 Apple 没有官方关联。

发布 ZIP 仅包含新增模块、针对固定上游版本的增量修改、构建脚本、测试和文档。没有打包原作应用、原始动画、音效、预计算光流或用户数据。预览展示新增的历史界面，使用自拟测试内容。

生成的应用包含原作程序、素材和第三方依赖，仅在下载者本地生成。请先确认自己的使用授权。向他人分发成品或用于商业用途前，请取得相应权利人的授权并遵守第三方许可。维护者没有为原作或其素材授予任何额外许可。

## 构建依赖

| 依赖 | 用途 |
| --- | --- |
| [Python](https://www.python.org/) · [uv](https://github.com/astral-sh/uv) | 隔离环境与依赖安装 |
| [Qt for Python](https://doc.qt.io/qtforpython-6/) · [PyObjC](https://pyobjc.readthedocs.io/) | 桌面 UI 与 macOS 原生视图 |
| [OpenCV](https://github.com/opencv/opencv) · [NumPy](https://numpy.org/) | 计算双向光流及逐帧检查 |
| [FFmpeg](https://ffmpeg.org/legal.html) · [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) · [libvpx](https://chromium.googlesource.com/webm/libvpx/) | 在本机提取 arm64 解码器，读取 VP9 透明通道 |
| [PyInstaller](https://pyinstaller.org/) · [Pillow](https://python-pillow.org/) · [psutil](https://github.com/giampaolo/psutil) | 应用封装、图像及进程支持 |

各依赖按其自身的许可证提供。构建脚本从上游和包索引下载所需文件，不在本仓库托管这些依赖。
