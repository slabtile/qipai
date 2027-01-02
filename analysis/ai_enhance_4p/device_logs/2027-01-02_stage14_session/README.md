# Stage 14 真机三局对局日志（2027-01-02，session 13）

- 构建：`ai-enhance-4p-stage2` @ `46579b026c8434c7ddc62c0784a483d8895019b8`（Stage 14：轮次安全门禁 / 余牌状态修复 / 决策 I/O 优化）
- APK：`build/DDZ_AI_Enhance.apk`，82,381 字节，SHA-256 `dd60e98319078e291b96b6d1ca05ff62df6533705b4b9176982d0df2041e179c`（2027-01-02 18:55:01 安装）
- 设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；`ddz.aienhance` enabled=1，作用域 `com.tencent.mm`
- 实测：3 局四人斗地主，18:56–19:04；logcat 为 `adb logcat -v threadtime` 连续采集（LAN IP 已替换为 `<lan-ip>`）

## 文件

| 文件 | 大小 | 说明 |
|---|---:|---|
| `DDZ_AI_Enhance_Status.json` | 1,864 | Stage 14 精简快照（见下“异常”）|
| `DDZ_AI_Enhance_Log.json` | 486,264 | 决策日志（滚动 200 条；本轮 36 条：30 `cocos_play` + 6 `cocos_order`）|
| `DDZ_AI_Enhance_Config.json` | 204 | 模块配置（未改动）|
| `logcat.txt` | 19,628,394 | 本轮原始 logcat（LAN IP 已遮盖）|

## 本轮统计（按时间过滤 `at >= 2027-01-02T10:55Z`）

- 决策：`cocos_play 30`（`protect_teammate 15`、`best_evaluated_candidate 10`、`no_legal_4p_response_pass 3`、`bomb_saved 2`）；`cocos_order 6`（均 `below_bid_threshold → finalOrder 3`）
- 轮次门禁：`turnGuardAccepted 30/30`，`turnChair=0`，`turnAgeMs` 均值 109.3 / 最大 128；本轮未出现非本机/过期/重复拒绝（`turnGuardNonLocal/Stale/Duplicate = 0`）
- 角色/余牌：`landlordRoleKnown=true 30/30`；`landlordSeat` = 1（20 条）/ 3（10 条）；`remainingReason` 全为 `deck_total_match`；`unseenValid` true 27（3 条无字段）；`riskSamplingUsed` true 27
- 四人白名单：`selectedRuleAllowed=true` 10/10（有实际选牌时）；`originalRuleAllowed=false` 23；`ruleRejectedCandidates` 合计 308（`ruleRejectedTypes`：7×155、13×66、14×66、10×9、25×7、0×5）；`catalogRuleRejectedCount>0` 24 条
- Stage 12 字段：`catalogReusedPlayCandidates=true` 3；`riskCandidatesEvaluated` 最大 16
- 耗时：`hookDurationMs` 均值 45.5 / 最大 121；`candidateGenerationMs` 均值 20.6 / 最大 49；`riskSamplingMs` 均值 3.4 / 最大 12；`searchDurationMs` 均值 2.5 / 最大 8
- 叫分→首张出牌（log 中最后一次 `cocos_order` → 其后第一条 `cocos_play`）：
  - 局1：10:57:09.709 → 10:57:37.222（≈27.5 s）
  - 局2：10:59:55.681 → 11:00:30.692（≈35.0 s）
  - 局3：11:02:42.692 → 11:02:54.358（≈11.7 s）
  （含发牌/等待其他玩家，非纯决策耗时）

## 异常：Status 快照未随对局刷新

- 设备 `DDZ_AI_Enhance_Status.json` 仅 1,864 字节，`at=18:56:21`，`lastStage=cocos_g_found`，
  `wphWrapped/mIcWrapped/playHooked=false`、`diag` 全 0、`playDecisions=[]`——**停在初始化早期，后续未再写**
  （疑似 Stage 14 “Status 写入 80ms 合并延迟 + 精简快照”的刷新问题；本轮完整决策都在 `DDZ_AI_Enhance_Log.json` 里）。
