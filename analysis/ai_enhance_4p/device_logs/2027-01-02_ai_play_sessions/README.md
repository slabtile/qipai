# AI 生效后的真机对局日志（session 5–9，2027-01-02）

设备：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485。
本目录记录 **Wkc 覆盖生效（客户端托管链路激活）之后** 每一轮真机对局的状态与决策日志
（`DDZ_AI_Enhance_Status.json` / `DDZ_AI_Enhance_Log.json` 存档副本）。
完整 logcat 与全部中间产物仅保留在本地 `F:\下载\DDZ\运行\DDZ_AI_Enhance_v3_Device_Test\`。

| 文件前缀 | 对应构建/轮次 | 主要发现 | 后续修复 |
|---|---|---|---|
| `s5_*` | 13:50 `f463fb4b`（Wkc=1→0 覆盖） | **AI 首次真正生效**：`wCalls=18, mIcCalls=18, hkjCalls=18, playDecisions=18`；但 d0 用 4×6 炸弹压地主首出、d3 用长炸 6×10、d2 `protect_teammate` 过牌、`landlordRemaining` 多为 -1 | 炸弹纪律（非紧急不用炸）、`pressure/urgent`、候选/风险链路、余牌读取 |
| `s6_*` | 14:25 `62bef362` | **整局一张不出**：13 条全部 `protect_teammate → pass`，`landlordSeat=-1`（全员不叫、系统自动分配地主时 `kxa` 为空） | `cocosReadLandlordSeat` 改优先读 `g.S.Xb.Dw`；`sameSide` 对未知地主返回 null 不再当队友 |
| `s7_*` | 14:36 `e63699a2` | `landlordSeat=3` 正常、`enemyRemaining` 从 d2 起有值；d13 **用大王压单张（原版用 2）**；开局 `remainingBySeat[3]=-1` | 提高大牌/王资源分（K0.32/A0.45/2 0.85/小王1.7/大王2.2）、`zw` 按座位兜底余牌、记录 `lastGiveStrength` |
| `s8_*` | 14:54 `9808d2f1` | d1/d2 连续回炸（敌不紧急）、d7 `pressure=true`（地主 4 张）仍 `protect_teammate` 过牌；候选池普遍只有 1–2 个 | pressure 区停用自动保护队友；候选全量尝试 `g.MH(... nYb:true)` + `g.Jtc` 过滤；`rawCandidateCount` |
| `s9_*` | 15:08 `36e64cc8` | `remainingBySeat` 完全自洽（25+17+14+20+32=108）；`bomb_saved`（地主出大王、仅炸弹可压 → 过牌）、pressure 下用炸弹拦截（d10 地主剩 5 张出对 2 → 4 张炸）；但 `rawCandidateCount==candidateCount`（2/1/7/3/2/3/9），`nYb` 未带来扩容 | pressure 区若队友剩 ≤2 张仍保护（本轮提交）；`nYb` 扩容未见效列为已知问题 |

## 关键读数（每个 Status.json 的 `cocos.diag`）

- `wkcForceHits`（500 左右）→ `Wkc` 覆盖生效
- `wCalls == wContextSet == mIcCalls == mIcCtx == hkjCalls == playDecisions`（5–18 次/局）→ 客户端托管出牌链路完整跑通
- `playDecisions[]` 字段：`reason/action/isLead/lastActor/landlordSeat/enemyRemaining/pressure/urgent/handSize/lastGiveSize/lastGiveType/lastGiveStrength/lastGiveIsBomb/rawCandidateCount/candidateCount/selected*/changed/ranked`

## 结论

- 叫分（`order(false)`→1 分，炸弹门槛）与出牌（Stage 3–8）策略**在真机上均已生效**，由客户端 `w_() → mIc → cocosDecidePlay → fJ → HKj` 链路执行。
- 已修 bug 列表见上表及 `analysis/ai_enhance_4p/DEVICE_VALIDATION_REPORT.md` 第 8 节。
- 剩余问题（候选池窄、`nYb` 扩容未生效、`no_native_candidates` 回退、启发式阈值未经大量样本校准等）见描述文件“存在问题”。
