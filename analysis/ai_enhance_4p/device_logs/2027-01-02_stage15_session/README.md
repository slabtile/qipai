# Stage 15 真机三局对局日志（2027-01-02，session 14）

- 构建：`ai-enhance-4p-stage2` @ `5b512408ffd966d497df9984d13e1695375a04ab`（Stage 15：队友保护触发地主威胁采样 + Status 循环引用修复）
- APK：`build/DDZ_AI_Enhance.apk`，82,381 字节，SHA-256 `b72e638a0a40085b246794d9eedc0448c0fe800891160344727ade463d47f92f`（2027-01-02 19:42:05 安装）
- 安装时已按约定删除旧 `DDZ_AI_Enhance_Log.json` / `Status.json`（保留 `Config.json`），因此本轮 Log 只有本次会话记录
- 设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；`ddz.aienhance` enabled=1，作用域 `com.tencent.mm`
- 实测：3 局四人斗地主，19:44–19:51；logcat 为 `adb logcat -v threadtime` 连续采集（LAN IP 已替换为 `<lan-ip>`）

## 文件

| 文件 | 大小 | 说明 |
|---|---:|---|
| `DDZ_AI_Enhance_Status.json` | 24,780 | 本轮 19:51 更新（Stage 15 修复生效，不再停在初始快照）|
| `DDZ_AI_Enhance_Log.json` | 121,017 | 本轮 47 条：`cocos_play 40` + `cocos_order 7` |
| `DDZ_AI_Enhance_Config.json` | 204 | 模块配置（未改动）|
| `logcat.txt` | 28,015,690 | 本轮原始 logcat（LAN IP 已遮盖）|

## 关键读数

- Status：`at=2027-01-02T11:51:02Z`、`lastStage=module_poll_gave_up`、`gFound=true`、`playHooked=true`、`mIcWrapped=true`、
  `turnListenerBusAttached=true`；`cocos.playDecisions`（精简快照）=12 条
  （`statusWriteFailures` / `lastStatusWriteError` 字段在 Status.json 中**未出现/未采集**）
- diag：`wCalls=40`、`mIcCalls=40`、`mIcCtx=40`、`turnEvents=444`、`turnGuardAccepted=40`、`turnGuardRejected=0`（NonLocal/Stale/Duplicate 均 0）、
  `lastTurnGuard={accepted:true,reason:'accepted',chair:0,seq:438,ageMs:105}`
- play reasons：`no_legal_4p_response_pass 15`、`protect_teammate 12`、`best_evaluated_candidate 7`、`bomb_saved 6`
- 地主：`landlordSeat` = 3（26 条）/ 2（14 条）
- Stage 15 采样字段：`landlordNextAfterSelf=true 0 / false 25（15 条无字段）`；`teammateLeadThreatReason` = `not_applicable 13`、`landlord_not_next 12`；
  `teammateLeadThreatSampled=true 0`、`teammateProtectionBypassed=true 0` → **本轮未出现“地主 seat=1（紧随本机）”的场景，威胁采样未被触发**
