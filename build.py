#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
跨平台打包脚本（Linux / macOS / Windows）。

用法：
    python3 build.py

它会：
  1. 在项目目录下创建虚拟环境 .build_venv（复用已有环境）；
  2. 在其中安装 PyInstaller 和 requests；
  3. 用 PyInstaller 打包当前平台的两种产物：
       - dist/bili_live_replay          单文件版（兼容旧版自动更新）
       - dist/onedir/bili_live_replay/  目录版（启动快，npm 版优先使用）
  4. 产物输出到 dist/ 目录（Windows 下为 bili_live_replay.exe）。
"""

import os
import subprocess
import sys
import venv
from pathlib import Path

if sys.version_info < (3, 10):
    raise SystemExit("build.py 需要 Python 3.10+（仅运行源码仍支持 Python 3.8+）。")

# Windows CI（如 GitHub Actions）默认用 cp1252 输出，打印中文会抛 UnicodeEncodeError，
# 这里强制把标准输出/错误切换为 UTF-8，保证各平台都能正常打印中文。
for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

BASE = Path(__file__).resolve().parent
VENV = BASE / ".build_venv"
RTHOOK = BASE / "pyinstaller_hooks" / "rthook_sigint.py"

# PyInstaller 的 pyiboot01_bootstrap / pyimod01_archive 会在所有运行时钩子之前执行。
# 自定义 --runtime-hook 盖不住这段窗口，所以构建时往 bootstrap 顶部注入一个
# 只依赖内置 _signal/os 的处理器；应用进入 main() 前会恢复默认 SIGINT 行为。
BOOTSTRAP_MARKER = "# PYI_QUIET_SIGINT_PATCH"
BOOTSTRAP_PATCH = '''# PYI_QUIET_SIGINT_PATCH: Ctrl+C during interpreter bootstrap should exit quietly.
import os as _pyi_os
import _signal as _pyi_signal

try:
    _pyi_signal.signal(_pyi_signal.SIGINT, lambda *_: _pyi_os._exit(130))
except (ValueError, OSError):
    pass


'''


def patch_pyinstaller_bootstrap(py):
    """让 PyInstaller 自身启动阶段收到 Ctrl+C 时安静退出，而不是打印 traceback。"""
    try:
        out = subprocess.check_output([
            str(py), "-c",
            "import pathlib, PyInstaller; "
            "print(pathlib.Path(PyInstaller.__file__).parent / 'loader' / 'pyiboot01_bootstrap.py')",
        ], text=True, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"警告：无法定位 PyInstaller bootstrap，启动阶段 Ctrl+C 仍可能打印 traceback: {e}",
              flush=True)
        return
    path = Path(out.strip())
    try:
        text = path.read_text(encoding="utf-8")
        if BOOTSTRAP_MARKER in text:
            return
        path.write_text(BOOTSTRAP_PATCH + text, encoding="utf-8")
        print(f"已注入启动阶段 Ctrl+C 处理：{path}", flush=True)
    except OSError as e:
        print(f"警告：无法修改 PyInstaller bootstrap: {e}", flush=True)


def run(cmd):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.check_call(cmd)


def venv_python():
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def main():
    py = venv_python()
    if not py.exists():
        print("创建虚拟环境 ...", flush=True)
        venv.create(VENV, with_pip=True)

    req = BASE / "requirements-build.txt"
    if not req.exists():
        raise SystemExit(f"缺少构建依赖锁文件: {req}")
    print("安装打包依赖（固定版本 + --require-hashes）...", flush=True)
    run([str(py), "-m", "pip", "install",
         "--require-hashes", "--only-binary=:all:",
         "-r", str(req)])

    patch_pyinstaller_bootstrap(py)

    if not RTHOOK.exists():
        raise SystemExit(f"缺少 PyInstaller 运行时钩子: {RTHOOK}")

    common = [
        "--name", "bili_live_replay",
        "--noconfirm", "--clean",
        "--runtime-hook", str(RTHOOK),
        str(BASE / "bili_live_replay.py"),
    ]

    print("开始打包单文件版 ...", flush=True)
    run([str(py), "-m", "PyInstaller", "--onefile",
         "--distpath", str(BASE / "dist"),
         "--workpath", str(BASE / "build" / "onefile"),
         "--specpath", str(BASE / "build" / "onefile"),
         *common])

    print("开始打包目录版（启动更快）...", flush=True)
    run([str(py), "-m", "PyInstaller", "--onedir",
         "--distpath", str(BASE / "dist" / "onedir"),
         "--workpath", str(BASE / "build" / "onedir"),
         "--specpath", str(BASE / "build" / "onedir"),
         *common])

    exe = "bili_live_replay.exe" if os.name == "nt" else "bili_live_replay"
    print("\n打包完成 ✅ 产物：", flush=True)
    print(f"  单文件版：{BASE / 'dist' / exe}", flush=True)
    print(f"  目录版  ：{BASE / 'dist' / 'onedir' / 'bili_live_replay' / exe}", flush=True)
    print("npm 版会优先使用目录版；单文件版仅用于兼容旧版自动更新和手动拷贝。", flush=True)


if __name__ == "__main__":
    main()
