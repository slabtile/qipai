# Stage 16 真机两局对局日志（2027-01-02，session 15）

- 构建：`ai-enhance-4p-stage2` @ `dbcefd8916f7924b497cfef670d941cc336eeb2a`（Stage 16：跟牌枚举修正 + 防拆炸弹）
- APK：`build/DDZ_AI_Enhance.apk`，86,477 字节，SHA-256 `b2a84159c9ded68bdca50a61d61cbb34f63dfa223fd6787fa46b7980efb41b14`（2027-01-02 20:47:02 安装）
- 安装时已按约定删除旧 `DDZ_AI_Enhance_Log.json` / `Status.json`（保留 `Config.json`）→ 本轮 Log 仅本次会话记录
- 设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；`ddz.aienhance` enabled=1，作用域 `com.tencent.mm`
- 实测：**2 局**四人斗地主（20:50–20:55）；logcat 为 `adb logcat -v threadtime` 连续采集（LAN IP 已替换为 `<lan-ip>`）

## 文件

| 文件 | 大小 | 说明 |
|---|---:|---|
| `DDZ_AI_Enhance_Status.json` | 24,284 | 本轮 20:55 更新（`playDecisions` 精简快照 12 条）|
| `DDZ_AI_Enhance_Log.json` | 139,531 | 本轮 24 条：`cocos_play 20` + `cocos_turn_guard 4` |
| `DDZ_AI_Enhance_Config.json` | 204 | 模块配置（未改动）|
| `logcat.txt` | 23,202,367 | 本轮原始 logcat（LAN IP 已遮盖）|

## 关键读数

- Status：`at=12:55:08Z`、`gFound=true`、`playHooked=true`、`mIcWrapped=true`、`turnListenerBusAttached=true`
- diag：`wCalls=24`、`mIcCalls=20`、`mIcCtx=20`、`turnEvents=231`、`turnGuardAccepted=20`、**`turnGuardRejected=4`（`turnGuardNonLocal=4`）**、Stale/Duplicate 0
- play reasons：`best_evaluated_candidate 9`、`protect_teammate 5`、`no_legal_4p_response_pass 5`、`bomb_saved 1`
- 地主：`landlordSeat` = 1（10 条）/ 2（10 条）——本轮出现过地主 seat=1（紧跟本机）场景
- 候选来源合计：`native_JG_Nuh 522`、`native_Ltc 34`、**`native_MH_follow_target 16`**、`native_mIc 7`、`native_MH_lead* 0`
- `bombSplitFilteredCandidates` 合计 49；`nativeRejectedReasons`：`native_response_rejected 6`、`candidate_not_in_hand 1`
