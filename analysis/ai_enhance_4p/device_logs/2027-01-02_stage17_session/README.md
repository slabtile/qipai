# Stage 17 真机两局对局日志（2027-01-02，session 16）

- 构建：`ai-enhance-4p-stage2` @ `9c41b6b5a60c1599c4b8b3f59622bc97c42b4a29`（Stage 17：拆炸弹回归修复 / 队友领出防守 / 最小充分炸弹 / 复杂牌型威胁 / 拆弹感知搜索）
- APK：`build/DDZ_AI_Enhance.apk`，90,573 字节，SHA-256 `e0595597a81e0090d1ed0d17eddca969f87ff6b932ce007535206a8382cd2dca`（2027-01-02 21:21:09 安装）
- 安装时按约定删除旧 `DDZ_AI_Enhance_Log.json` / `Status.json`（保留 `Config.json`）→ 本轮 Log 仅本次会话记录
- 设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；`ddz.aienhance` enabled=1，作用域 `com.tencent.mm`
- 实测：**2 局**四人斗地主（21:25–21:32）；logcat 为 `adb logcat -v threadtime` 连续采集（LAN IP 已替换为 `<lan-ip>`）

## 文件

| 文件 | 大小 | 说明 |
|---|---:|---|
| `DDZ_AI_Enhance_Status.json` | 23,999 | 本轮 21:32 更新（`playDecisions` 精简快照 12 条）|
| `DDZ_AI_Enhance_Log.json` | 90,640 | 本轮 24 条：`cocos_play 17` + `cocos_turn_guard 7` |
| `DDZ_AI_Enhance_Config.json` | 204 | 模块配置（未改动）|
| `logcat.txt` | 19,567,914 | 本轮原始 logcat（LAN IP 已遮盖）|

## 关键读数

- Status：`at=13:32:30Z`、`lastStage=cocos_play_hooked`、`gFound=true`、`playHooked=true`、`mIcWrapped=true`
- diag：`wCalls=24`、`mIcCalls=17`、`mIcCtx=17`、`turnEvents=255`、`turnGuardAccepted=17`、**`turnGuardRejected=7`（`turnGuardNonLocal=7`）**、Stale/Duplicate 0
- play reasons：`no_legal_4p_response_pass 9`、`best_evaluated_candidate 5`、`protect_teammate 3`
- 地主：`landlordSeat` = 3（13 条）/ 2（4 条）
- Stage 17 新字段：`bombResponseMode`：`none 7`、**`weakest_sufficient_bomb 1`**；`defensiveBombOverride`：False 8；`searchWeight` 0.44（8 条）；`bombSplitFilteredCandidates` 合计 4
- 候选来源合计：`native_JG_Nuh 276`、`native_Ltc 22`、`native_MH_follow_target 15`、`native_mIc 9`、`native_MH_lead* 0`
