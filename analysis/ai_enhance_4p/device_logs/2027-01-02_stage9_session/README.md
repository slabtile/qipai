# Stage 9 真机三局对局日志（2027-01-02，session 10）

- 构建：`ai-enhance-4p-stage2` @ `fb4bd1d878db5d779305aef0e7a17f59e350fb41`（Stage 9，原生候选生成 `JG.Nuh` + 108 张状态校验）
- APK：`build/DDZ_AI_Enhance.apk`，70,093 字节，SHA-256 `4bef8cda4f00ba6edf28c2e07d2b803e5a785ae8ff6526c033174d143112e865`（2027-01-02 16:11:49 安装）
- 设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；`ddz.aienhance` enabled=1，作用域 `com.tencent.mm`
- 用户实测：3 局四人斗地主（含叫地主、跟牌、领出、队友/对手出牌）

## 文件

| 文件 | 大小 | 说明 |
|---|---:|---|
| `DDZ_AI_Enhance_Status.json` | 124,408 | 模块状态：`cocos.playDecisions[40]`、`cocos.diag`（含 `wkcPatched/wkcForceHits/wCalls/mIcCalls/hkjCalls` 等） |
| `DDZ_AI_Enhance_Log.json` | 221,666 | 决策日志（含 `cocos_order` 与 `cocos_play` 记录，滚动 200 条） |
| `DDZ_AI_Enhance_Config.json` | 204 | 模块配置（未改动） |
| `logcat.txt` | 2,221,777 | 本轮 `adb logcat -d -v threadtime` 原始日志（采集于 3 局结束后） |

## 快速读数（来自 `DDZ_AI_Enhance_Status.json`）

- `playDecisions = 40`：reason 计数 `best_evaluated_candidate 15`、`no_native_candidates 15`、`protect_teammate 5`、`bomb_saved 5`
- `remainingValid = 24/40`、`unseenValid = 21/40`（其余记录处于早期无 `remainingValid` 字段/不可判定）
- `candidateGenerationMs`：均值 ≈ 13.97 ms，最大 57 ms（n=40）
- `candidateSourceCounts` 合计：`native_JG_Nuh 722`、`native_Ltc 72`、`native_mIc 13`、`native_MH_* 0`
- `candidateCount` 最大 31；`candidateTruncatedCount` 事件 0

（详细分析/报告由 Stage 9 任务后续步骤在本地 `build\stage9_device_logs\` 生成并另行提交。）
