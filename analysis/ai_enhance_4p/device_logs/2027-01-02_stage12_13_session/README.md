# Stage 12/13 真机三局对局日志（2027-01-02，session 12）

- 构建：`ai-enhance-4p-stage2` @ `f50f66567411fd0d12d3e5069f040df685984e37`（Stage 12 首出性能优化 + Stage 13 地主/运行态状态恢复）
- APK：`build/DDZ_AI_Enhance.apk`，74,189 字节，SHA-256 `c5fa63f6548149974869e678ec6788ee1eb25963e09d9a4c2f34ff49c13ba8a8`（2027-01-02 18:08:24 安装）
- 设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；`ddz.aienhance` enabled=1，作用域 `com.tencent.mm`
- 用户实测：3 局四人斗地主；logcat 为 `adb logcat -v threadtime` 连续采集（本机局域网 IP 已替换为 `<lan-ip>`，原始文件保留本地 `build\stage12_13_device_logs\logcat_live.txt`）

## 文件

| 文件 | 大小 | 说明 |
|---|---:|---|
| `DDZ_AI_Enhance_Status.json` | 176,890 | 模块状态（本轮 18:23 更新，`playDecisions=40`，含 Stage 12/13 新字段） |
| `DDZ_AI_Enhance_Log.json` | 395,554 | 决策日志（本轮 18:23 更新） |
| `DDZ_AI_Enhance_Config.json` | 204 | 模块配置（未改动） |
| `logcat.txt` | 27,255,849 | 本轮原始 logcat（LAN IP 已遮盖） |

## 快速计数（来自 `DDZ_AI_Enhance_Status.json`）

- `playDecisions = 40`：`best_evaluated_candidate 16`、`protect_teammate 12`、`no_legal_4p_response_pass 9`、`bomb_saved 3`
- `diag`：`wCalls=49`、`mIcCalls=49`、`mIcCtx=49`、`hkjCalls=49`、`wkcForceHits=1600`
