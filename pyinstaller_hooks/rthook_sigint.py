# -*- coding: utf-8 -*-
"""PyInstaller 运行时钩子：启动阶段收到 Ctrl+C 时安静退出。

PyInstaller 自带的运行时钩子（pyi_rth_inspect 等）会在应用代码之前执行。
如果用户在这段时间按 Ctrl+C，默认的 KeyboardInterrupt 会打印一大段
"Failed to execute script 'pyi_rth_inspect'" 的 traceback。

自定义运行时钩子会先于 PyInstaller 内置钩子执行，因此这里先把 SIGINT
换成直接退出；应用脚本在进入 main() 之前会恢复默认的 SIGINT 处理器，
让正常运行期间的 Ctrl+C 仍然走清理流程。
"""

import os
import signal


def _exit_on_sigint(signum, frame):
    os._exit(130)


try:
    signal.signal(signal.SIGINT, _exit_on_sigint)
except (ValueError, OSError):
    pass
