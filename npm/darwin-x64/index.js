"use strict";
const fs = require("fs");
const path = require("path");
const exe = process.platform === "win32" ? ".exe" : "";
const legacy = path.join(__dirname, "bin", "bili_live_replay" + exe);
const onedir = path.join(__dirname, "bin", "app", "bili_live_replay" + exe);
// 目录版启动更快；旧版包只有单文件版，继续兼容。
module.exports = fs.existsSync(onedir) ? onedir : legacy;
