#!/usr/bin/env node
"use strict";

const { spawn } = require("child_process");

// 各平台的预编译二进制包
const PACKAGES = {
  "linux-x64": "@miaodashi/bili_live_replay-linux-x64",
  "darwin-x64": "@miaodashi/bili_live_replay-darwin-x64",
  "darwin-arm64": "@miaodashi/bili_live_replay-darwin-arm64",
  "win32-x64": "@miaodashi/bili_live_replay-win32-x64",
};

const key = `${process.platform}-${process.arch}`;
const pkgName = PACKAGES[key];

if (!pkgName) {
  console.error(`不支持当前平台: ${process.platform}-${process.arch}`);
  process.exit(1);
}

let binaryPath;
try {
  binaryPath = require(pkgName);
} catch (err) {
  console.error(`缺少平台二进制包 ${pkgName}，请手动安装: npm install ${pkgName}`);
  process.exit(1);
}

const child = spawn(binaryPath, process.argv.slice(2), { stdio: "inherit" });

// 终端会把 Ctrl+C 发给同一前台进程组里的 Python 子进程，这里不要再转发一次：
// POSIX 上会造成重复 SIGINT；Windows 上 child.kill("SIGINT") 会直接 TerminateProcess，
// 让 Python 来不及清理临时文件。保持父进程存活，等子进程退出后按其状态退出。
process.on("SIGINT", () => {
  // Windows 上 child.kill("SIGINT") 等价于 TerminateProcess，会跳过 Python 清理；
  // 控制台 Ctrl+C 已经会发给子进程，这里只保持父进程存活等待它退出。
  // POSIX 上如果极端情况下子进程没收到信号，2 秒后再兜底转发一次。
  if (process.platform !== "win32") {
    setTimeout(() => {
      if (child.exitCode === null && child.signalCode === null) {
        try {
          child.kill("SIGINT");
        } catch (_) {
          // 子进程可能刚好退出
        }
      }
    }, 2000).unref();
  }
});

// SIGTERM 不会由终端 Ctrl+C 产生，需要显式转发给子进程。
process.on("SIGTERM", () => {
  if (child.exitCode === null && child.signalCode === null) {
    try {
      child.kill("SIGTERM");
    } catch (_) {
      // 子进程可能刚好退出
    }
  }
});

child.on("error", (err) => {
  console.error(`无法运行 ${binaryPath}: ${err.message}`);
  process.exit(1);
});

child.on("close", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code == null ? 1 : code);
});
