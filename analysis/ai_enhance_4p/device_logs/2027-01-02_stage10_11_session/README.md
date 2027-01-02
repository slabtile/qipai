# Stage 10/11 真机三局对局日志（2027-01-02，session 11）

- 构建：`ai-enhance-4p-stage2` @ `36ba33ef0aa1066f3a1af5bf3b1c5d7b18a8670b`（Stage 10 四人牌型规则过滤 + Stage 11 庄家未知关闭敌方推断）
- APK：`build/DDZ_AI_Enhance.apk`，70,093 字节，SHA-256 `6c4ec63ebe848e5e6f5eb21356a0774fe4ff4036a00669f5a09195d639b4ec0d`（2027-01-02 16:54:34 安装）
- 设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；`ddz.aienhance` enabled=1，作用域 `com.tencent.mm`
- 用户实测：3 局四人斗地主（17:05–17:19 期间，logcat 采集 17:04 起）
- 文件：`logcat.txt`（30,814,538 B，`adb logcat -v threadtime` 连续采集；本机局域网 IP 已替换为 `<lan-ip>`，原始文件保留本地 `build\stage10_11_device_logs\logcat_live.txt`）

## 注意：本轮设备上的模块 JSON 未更新

- 设备 `…/wxanewfiles/f285624141385ff6b6ffeb55271412c9/DDZ_AI_Enhance_Status.json` 与 `DDZ_AI_Enhance_Log.json`
  在 17:00 之后**没有被写入**（mtime 仍为 16:25/16:26，内容 SHA-256 与上一轮 `2027-01-02_stage9_session` 完全相同）。
- 因此本目录**只包含本轮 logcat**；本轮没有可用的 `cocos.playDecisions` 状态记录。
- logcat 可见：模块 Java 侧正常加载（17:05 `module_loaded` ×多个微信进程）、`v8_r_hooks=1`、
  `prelude_injected` 13 次（appbrand1）——但 JS 侧状态文件未落盘，原因待排查。
