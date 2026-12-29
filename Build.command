#!/bin/bash
set -eu
cd "$(dirname "$0")"
if ! /usr/bin/xcode-select -p >/dev/null 2>&1; then
  echo '需要先安装 Apple 命令行工具。请在终端执行 xcode-select --install，安装完成再运行此文件。'
  exit 1
fi
exec /usr/bin/python3 tools/build.py "$@"
