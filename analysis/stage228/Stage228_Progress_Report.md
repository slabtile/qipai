# Stage228 阶段报告：玩法层暂停/恢复调用方全量源码还原（38 方法 / 53 调用映射）

## 0. 阶段范围与约束

**目标**：承接 Stage227（暂停/恢复 API、原因枚举、`PauseForever` 外部调用方、重连缓存链），把**剩余的全部别名解析分发器状态通道调用方法**
（`Pause`/`PauseForTime`/`PauseForever`/`Resume`/`IsPauseBy`/`IsPaused`/`HasPendingHoldableMsg`/`ForceResume`/`GetActivePauseReasonsStr`/`OnLeaveRoom` 的
`.c.Instance.` 外部调用）从索引推进到**源码级还原**，并补充重连/离房/回放三个方法；同时用自动提取的调用映射表把每个调用点映射到 67313 原因枚举值。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、基线 wxapkg 哈希与 Stage224–227 的 Source Index（用于排除已还原方法）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–227 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；本报告中的语义说明为静态分析注记。

## 1. 还原方法与产物

- 切片：沿用 `find_exact(module, name, expected_start)`（按绝对起始偏移精确命中 `name(args){...}`，`match_brace` 配对）并校验 `expected_len`；
  对 80630 两个同名 `execute` 分别以 275639（HoldMessageOp）与 276730（ReleaseMessageOp）定位。
- 调用映射：对每个切片按该模块头部 `X=t(67313)` 解析出的别名集合，匹配 `X.c.Instance.<channel>(`；取首个顶层实参（括号/引号感知的 `first_arg`），
  若形如 `X.n.<Reason>` 则查 67313 头部枚举（379 项）得到 `reason_name/reason_value`。
- 校验：38 个 `.js` 切片逐一 `node --check` 通过（包入 `class __C {...}`）；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| gameplay（状态通道调用方） | 35 | 19,613 | 出牌管线/发牌/排序/多倍/百搭/旋转/场景/入房/`ForceResume`/状态探针/引导 |
| reconnect_extra | 2 | 2,579 | 25143 `OnEnterRoomByQuickEnd`（2,305B）、43213 `LeaveRoom`（274B） |
| playback | 1 | 918 | 65533 `Next`（`IsPaused()` 回放分支） |
| **合计** | **38** | **23,110** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage228_Source_Index.csv`） |

> 字节口径：`38927 ShowMultiValue` 字符跨度 735 / UTF-8 743B（含中文），`25143 OnEnterRoomByQuickEnd` 字符跨度 2,285 / UTF-8 2,305B（含中文），其余为 ASCII。

切片与调用映射（`calls` 列来自 `Stage228_Pause_Resume_Call_Map.csv`，`X.n.<Reason>` 已解析为原因名=枚举值）：

| 组 | module | 方法 | 偏移 [start, end) | 字节 | 调用（channel:reason=value） |
|---|---|---|---:|---:|---|
| gameplay | 23427 | `safeReleaseMessageQueue` | 266533–266740 | 207 | IsPauseBy:GiveCardPipelineHold=364; Resume:GiveCardPipelineHold=364 |
| gameplay | 36050 | `execute` | 272057–273433 | 1376 | IsPauseBy（动态 `c=a.resolveHoldReason(this.slotName)`） |
| gameplay | 80630 | `execute`（HoldMessageOp） | 275639–275762 | 123 | Pause:GiveCardPipelineHold=364 |
| gameplay | 80630 | `execute`（ReleaseMessageOp） | 276730–276926 | 196 | IsPauseBy:GiveCardPipelineHold=364; Resume:GiveCardPipelineHold=364 |
| gameplay | 69641 | `SendGameSoMsg` | 629705–630056 | 351 | IsPaused; ForceResume（`"PbGameSvrSimulatorBase SendGameSoMsg"`） |
| gameplay | 74326 | `BeforeAnim` | 829285–829826 | 541 | Pause:GiveCardAnim=30（8e3 ms + 回调） |
| gameplay | 74326 | `ResumeMsg` | 829826–829876 | 50 | Resume:GiveCardAnim=30 |
| gameplay | 73544 | `dispose` | 988418–988612 | 194 | Resume:DealCardAnim=20 |
| gameplay | 73544 | `OnEventDealCard` | 990563–991743 | 1180 | Pause:DealCardAnim=20; Resume:DealCardAnim=20 |
| gameplay | 73544 | `OnEventDealOneCard` | 991743–991956 | 213 | Pause:DealCardAnim=20; Resume:DealCardAnim=20 |
| gameplay | 73544 | `OnEventDealOneCardToAllSerially` | 991956–992195 | 239 | Pause:DealCardAnim=20; Resume:DealCardAnim=20 |
| gameplay | 43092 | `PlayInsertSelf` | 994375–994870 | 495 | Pause:BottomCardInsertHandAnim=21; Resume:BottomCardInsertHandAnim=21 |
| gameplay | 48755 | `PlayCardTypeAnim` | 1004740–1005607 | 867 | IsPauseBy/Pause/Resume:GiveCardAnim=30 |
| gameplay | 630 | `OnEventNotifyMultiUpResult` | 1020583–1021017 | 434 | Pause/Resume:MultiUpEnd=22（2s 定时） |
| gameplay | 6874 | `PauseMsgIfAllPlayerDone` | 1024468–1024627 | 159 | PauseForTime:BeforeOrderResult=23（500ms） |
| gameplay | 6874 | `OnEventOrderResultRsp` | 1025527–1025864 | 337 | PauseForTime:OnOrderResult=39（`OrderResultPauseTimeMS`） |
| gameplay | 6874 | `ShowOrderResult` | 1026094–1027229 | 1135 | Pause:OrderResult=24; Resume:OrderResult=24（1s 定时） |
| gameplay | 62995 | `OnEventNotifySelectBeneathResult` | 1038828–1039015 | 187 | PauseForTime:OnNotifySelectBeneathResult=27（2s/3s） |
| gameplay | 11557 | `OnEventNofityUIShowWild` | 1042360–1043492 | 1132 | Pause/Resume:DelayShowWildCard=1 |
| gameplay | 16155 | `LeaveRoomForChangeScene` | 1049996–1050095 | 99 | ForceResume（`"ServiceRoomHelper.LeaveRoom"`） |
| gameplay | 16155 | `EnterRoomSuccessImpl` | 1058300–1061246 | 2946 | Pause:LoadStageResDownload=372 |
| gameplay | 84129 | `UILeaveRoomHoldService` | 1075018–1075224 | 206 | ForceResume（`"UILeaveRoomHoldService"`） |
| gameplay | 29820 | `OnEventStageAssetsReady` | 1085150–1085298 | 148 | Resume:TransitionAni=32（1s 延时） |
| gameplay | 95795 | `FinishWaitForUserEnter` | 1202967–1203307 | 340 | Resume:InRoomLoadAvatar=35 |
| gameplay | 95795 | `OnEventPreEnterRoom` | 1203722–1204621 | 899 | Pause:InRoomLoadAvatar=35 |
| gameplay | 86939 | `InitCommonSettings` | 1259544–1260038 | 494 | Resume:LoadStageResDownload=372 |
| gameplay | 38927 | `ShowMultiValue` | 1482261–1482996 | 743 | Pause/Resume:MultiUpAnim=34（3e3） |
| gameplay | 82602 | `ResumeRotationAnimHold` | 1485817–1485955 | 138 | Resume:BottomCardsRotationAnim=36 |
| gameplay | 82602 | `PlayShowBottomCrdAnim` | 1486005–1486699 | 694 | Pause:BottomCardsRotationAnim=36（3e3） |
| gameplay | 63415 | `PlayTipsAnim` | 1516873–1517549 | 676 | Resume:RunFastOrderAnim=28 |
| gameplay | 63415 | `PlayAnim` | 1519539–1519788 | 249 | Pause:RunFastOrderAnim=28 |
| gameplay | 77073 | `PlayTipsAnim` | 1521007–1521591 | 584 | Resume:RunFastOrderAnim=28 |
| gameplay | 77073 | `PlayAnim` | 1523581–1523830 | 249 | Pause:RunFastOrderAnim=28 |
| gameplay | 70327 | `OnGiveCardTimeupCommon` | 1651188–1652215 | 1027 | IsPaused; HasPendingHoldableMsg; GetActivePauseReasonsStr |
| gameplay | 21920 | `OnEventTSDKStartGame` | 4260865–4261570 | 705 | PauseForTime:MjpGameStart=92（1e3*clip.length） |
| reconnect_extra | 25143 | `OnEnterRoomByQuickEnd` | 651194–653479 | 2305 | state_clear：`m_pendingReconnectLoginAction=null` |
| reconnect_extra | 43213 | `LeaveRoom` | 487564–487838 | 274 | OnLeaveRoom |
| playback | 65533 | `Next` | 575413–576331 | 918 | IsPaused |

## 2. 原因枚举使用分布（Stage228 调用映射汇总）

- 调用映射 `Stage228_Pause_Resume_Call_Map.csv` 共 **53 行**：52 条 dispatcher 调用 + 1 条 `state_clear`。
- 按通道：`Pause=16`、`Resume=19`、`PauseForTime=4`、`PauseForever=0`、`IsPauseBy=4`、`IsPaused=3`、`HasPendingHoldableMsg=1`、`ForceResume=3`、
  `GetActivePauseReasonsStr=1`、`OnLeaveRoom=1`。
- 17 个不同的字面量原因（value 升序）：

| 原因 | 值 | 次数 | 调用方法（module:method） |
|---|---:|---:|---|
| DelayShowWildCard | 1 | 2 | 11557 OnEventNofityUIShowWild |
| DealCardAnim | 20 | 7 | 73544 OnEventDealCard / OnEventDealOneCard / OnEventDealOneCardToAllSerially / dispose |
| BottomCardInsertHandAnim | 21 | 2 | 43092 PlayInsertSelf |
| MultiUpEnd | 22 | 2 | 630 OnEventNotifyMultiUpResult |
| BeforeOrderResult | 23 | 1 | 6874 PauseMsgIfAllPlayerDone |
| OrderResult | 24 | 2 | 6874 ShowOrderResult |
| OnNotifySelectBeneathResult | 27 | 1 | 62995 OnEventNotifySelectBeneathResult |
| RunFastOrderAnim | 28 | 4 | 63415 / 77073 PlayAnim / PlayTipsAnim |
| GiveCardAnim | 30 | 5 | 48755 PlayCardTypeAnim; 74326 BeforeAnim / ResumeMsg |
| TransitionAni | 32 | 1 | 29820 OnEventStageAssetsReady |
| MultiUpAnim | 34 | 2 | 38927 ShowMultiValue |
| InRoomLoadAvatar | 35 | 2 | 95795 FinishWaitForUserEnter / OnEventPreEnterRoom |
| BottomCardsRotationAnim | 36 | 2 | 82602 PlayShowBottomCrdAnim / ResumeRotationAnimHold |
| OnOrderResult | 39 | 1 | 6874 OnEventOrderResultRsp |
| MjpGameStart | 92 | 1 | 21920 OnEventTSDKStartGame |
| GiveCardPipelineHold | 364 | 5 | 23427 safeReleaseMessageQueue; 80630 Hold/Release execute |
| LoadStageResDownload | 372 | 2 | 16155 EnterRoomSuccessImpl; 86939 InitCommonSettings |

- **动态原因**：`36050 WaitForAnimationOp.execute` 使用 `let c=a.resolveHoldReason(this.slotName); if(!n.c.Instance.IsPauseBy(c)) ...`（原因由算子槽位映射，静态不可枚举；未展开 `resolveHoldReason`）。
- **ForceResume 字符串标签**：`"PbGameSvrSimulatorBase SendGameSoMsg"`（69641）、`"ServiceRoomHelper.LeaveRoom"`（16155）、`"UILeaveRoomHoldService"`（84129）——`ForceResume(o)` 仅记录日志并清空 `m_holdDict`，不依赖 `o` 查表。
- 枚举沿用 Stage227 的 379 项（0..378），Stage228 未改动任何枚举值。

## 3. 关键调用方语义

- **抓牌管线（GiveCardPipelineHold=364）**：`80630 HoldMessageOp.execute` 在消息处理管线中调用 `Pause(GiveCardPipelineHold)`；`ReleaseMessageOp.execute` 与 `23427 safeReleaseMessageQueue` 以 `IsPauseBy` 守卫后 `Resume` 同一原因；`36050 WaitForAnimationOp.execute` 解析槽位对应原因后 `IsPauseBy(c)`，未暂停则跳过等待。`73544` 发牌（`DealCardAnim=20`）与 `74326/48755`（`GiveCardAnim=30`）均成对 `Pause/Resume`。
- **带超时的暂停**：`74326 BeforeAnim` 调用 `Pause(GiveCardAnim,8e3,cb)`（8s 超时回调 `AfterAnim(v,E)`，超时参数 `E=1`）；`6874 OnEventOrderResultRsp` 以 `T.Kv.OrderResultPauseTimeMS` 为时长；`62995` 按 `SelectBeneathViewChair` 选 2e3/3e3；`630`/`6874 ShowOrderResult`/`29820`/`21920` 使用 2s/1s/1s/动画时长。
- **回放分支（65533 `Next`）**：`this.Pause()` 后 `!b.c.Instance.IsPaused()||a?(super.Next(),C.I.Info("PlayBack, SuperNext"))`，否则继续播放（`m_bSendMsgWithForceResume=!0`、`SuspendUIEvents()`、`emit(109123)`、`resumeEvent()`、`emit(109396)`、`emit(109073)`、必要时 `this.Resume()`、`resumeEvent()` + `ResumeMsgAll()`）。与 69641 `SendGameSoMsg` 的 `IsPaused()&&m_bSendMsgWithForceResume&&ForceResume(...)` 配对。
- **超时保护（70327 `OnGiveCardTimeupCommon`）**：`IsPaused() && HasPendingHoldableMsg() && IsFightMode(GetPlayModeBySceneID($e.n.SceneID))` 时直接 return 并记录 `OnGiveCardTimeupCommon skip: dispatcher paused with pending msgs, reasons=${GetActivePauseReasonsStr()}`；这是 `HasPendingHoldableMsg()` 与 `GetActivePauseReasonsStr()` 的唯一调用点。
- **离房（43213 `LeaveRoom`）**：`u.c.Instance.OnLeaveRoom()` → `a.n.LeaveRoom()`；结果 `123070027` 时 `CancelEnterRoom()` 并下一帧调用 `InGameListener.OnLeaveRoomEnd(0,null)`；最后 `emit(25036)`。
- **快速进房结束（25143 `OnEnterRoomByQuickEnd`）**：先把 `m_sceneIdIfLockState=!1`、`m_pendingReconnectLoginAction=null`，通知 `m_pEvtRecord`，`emit(25004,z)`；后续成功路径解码 `EN3(Ye)` 等（与重连 pending 链在 Stage227 的清理路径互补）。

## 4. 状态通道调用全量闭合（与 Stage227 修正）

- Stage227 报告中“剩余 43 个方法”为误算：Stage227 的 49 个唯一包含方法中，已有 **14** 个在之前阶段还原（Stage224 1：7639 `bindDependencyEvent`；Stage226 5：82924 `RequestStartGame`、
  95795 `AutoStartGame`、10656/86944 `dispose`、4700 `AutoStartGame`；Stage227 8：25143 `OnEnterRoomEnd`、91761 `OnResult`、33455 `DoPause`/`DoResume`、
  21920 `PauseServerMsg`/`ResumeServerMsg` ×2），剩余 **35** 个，Stage228 全部还原（另加 3 个补充方法，共 38 个切片）。
- 全量对账（Stage227 别名解析总数 = 之前阶段 + Stage228）：
  - `Pause` 17 = 1（Stage226 82924）+ **16**（本阶段）
  - `Resume` 28 = 9（Stage224 7639 1 + Stage226 95795/4700/10656/86944 4 + Stage227 33455 DoResume、25143 OnEnterRoomEnd、21920 ×2）+ **19**（本阶段）
  - `PauseForTime` 4 = **4**（本阶段）
  - `PauseForever` 6 外部 = Stage224 7639 1 + Stage227 5（25143 OnEnterRoomEnd、91761 OnResult、33455 DoPause、21920 ×2）
  - `IsPauseBy` 9 = Stage227 5（33455 ×2、21920 ×3）+ **4**（本阶段）
  - `IsPaused` 5 = Stage227 2（25143 ×2）+ **3**（本阶段：69641、70327、65533）
  - `HasPendingHoldableMsg` 1 = **1**（本阶段 70327）
  - `ForceResume` 3 = **3**（本阶段 69641/16155/84129）
  - `GetActivePauseReasonsStr` 1 = **1**（本阶段 70327）
  - `OnLeaveRoom` 外部 1 = **1**（本阶段 43213）
- 结论（A→C）：核心包内除 67313 内部调用外，上述 10 个状态通道的**全部别名解析调用点均已有源级切片**；不存在遗漏的 chunk 别名（头部扫描 39 个模块 `t(67313)`，已全部覆盖）。

## 5. 状态调用事实（`Stage228_State_Call_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | Stage228 caller methods | 38 | 35 gameplay + 2 reconnect_extra（25143 OnEnterRoomByQuickEnd、43213 LeaveRoom）+ 1 playback（65533 Next） |
| F-02 | Stage228 dispatcher state calls | 52 | 16/19/4/4/3/1/3/1/1（Pause/Resume/PauseForTime/IsPauseBy/IsPaused/HasPendingHoldableMsg/ForceResume/GetActivePauseReasonsStr/OnLeaveRoom）+ 1 state_clear |
| F-03 | Stage227 remaining-count correction | 35（Stage227 报告写 43） | 49 唯一方法 = 已还原 14（224 1 + 226 5 + 227 8）+ 剩余 35 |
| F-04 | ForceResume callers | 3 | 69641、16155、84129 |
| F-05 | OnLeaveRoom callers | 2 total（67313 定义 + 1 调用） | 43213 LeaveRoom；结果 `123070027` → `OnLeaveRoomEnd(0,null)` |
| F-06 | GiveCardPipelineHold pairing | 364 | 80630 Hold/Release execute + 23427 safeReleaseMessageQueue |
| F-07 | HasPendingHoldableMsg caller | 1 | 70327 OnGiveCardTimeupCommon |
| F-08 | IsPaused callers total | 5 | 65533 Next、69641 SendGameSoMsg、25143 ×2、70327 OnGiveCardTimeupCommon |
| F-09 | OnEnterRoomByQuickEnd | 2285B | 25143：`m_sceneIdIfLockState=!1`、`m_pendingReconnectLoginAction=null`、通知 m_pEvtRecord |
| F-10 | Distinct literal pause reasons used in Stage228 | 17 | 见 §2 表 |

## 6. 证据等级

- **A 静态源码（本阶段新增）**：38 方法切片（23,110B）偏移精确、`node --check` 通过；调用映射 53 行由切片原文自动提取并与 67313 枚举核对；各配对（Pause/Resume）均为原文切片。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。各动画暂停/恢复实际触发时序未运行验证。
- **C 交叉印证**：Stage228 通道计数与 Stage227 事实 F-04/F-05/F-06 及别名解析总数完全对账（§4）；`GiveCardPipelineHold` 的 Pause/Resume 成对；`ForceResume` 字符串标签与 `ForceResume(o)` 日志参数一致；
  `m_bSendMsgWithForceResume` 在 65533 `Next` 置位、在 69641 `SendGameSoMsg` 消费并 `ForceResume`。
- **D 未确定**：`resolveHoldReason(slotName)` 的槽位→原因映射（36050 动态原因）；真实运行时暂停/恢复顺序；`IsPauseMsgCrossStageGameResult` 仍无 `=!0` 静态赋值（Stage227 结论沿用）。

## 7. 自测结果

`tools/test_stage228_tools.py` → `Stage228_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：38 个切片逐一与源 `[start:end)`、字节长度、SHA-256 相等；总字节 23,110。
4. `restored_js_syntax_valid`：38 个 `.js` 切片 `node --check` 全部通过。
5. `give_card_pipeline_and_anim_callers_restored`：80630/74326/29820/23427 全文全等断言 + 各动画/场景/入房调用方关键原文断言（含 `PauseForTime` 时长表达式）。
6. `force_resume_and_state_probe_callers_restored`：16155 全文全等；69641/84129/70327 关键原文；65533 `Next` 回放分支；43213 `LeaveRoom`（含结果码分支）；25143 `OnEnterRoomByQuickEnd`。
7. `call_map_matches_channels_and_reasons`：53 行 D-01..D-53；通道计数 16/19/4/4/3/1/3/1/1/0 + state_clear 1；18 个指定行原因名/值与 67313 枚举一致；全部 `restored_ref` 存在。
8. `all_state_channel_callers_now_covered`：Stage228 计数 + 前阶段计数 = Stage227 别名解析总数（17/28/4/9/5 等），并核对前阶段 Source Index 中对应方法起始偏移存在。
9. `stage228_facts_counted`：F-01..F-10 值 38/52/35/3/2/364/1/5/2285B/17 与 key evidence。
10. `previous_stage_sentinels_unchanged`：Stage222 P3、Stage223、Stage224、Stage225、Stage226、Stage227 报告/索引哈希不变。

## 8. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage227 | Stage228 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 95% | 14.25% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 63% | 65% | 13.00% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 32% | 36% | 7.20% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 65.25% | — | **66.45%** |

- 说明：Stage228 把 C 提高 2 个百分点（全部状态通道调用点与原因映射静态闭合），D 提高 4 个百分点（玩法层动画暂停/恢复配对与回放/超时语义）；
  数值为工程范围加权估算，非字节级源码恢复率或最终交付率。

## 9. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `PauseForever(LoadGameRes)`/`Pause(GiveCardAnim)`/`Resume` 实际时序、`ForceResume`、`m_msgListAfterReconnect` 回放；当前仍仅 Stage222 P3 注册瞬间。
2. **`36050 resolveHoldReason(slotName)`**：槽位名→暂停原因的静态/运行时映射未展开（D）。
3. **`IsPauseMsgCrossStageGameResult=!0` 来源**：module 20939 配置之外无静态赋值（D）。
4. **module 65333 `OtherInfo.Value` 编解码**（`gMK/kCg/V4p`）与 `OnRoomNotify` 其它 case（15/24/25 等 TLV 字段）。
5. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
6. **归档**：本阶段产物按 Stage220–227 结构上传 GitHub（`recovery_stages/stage228/` + `analysis/stage228/` 镜像）。

## 10. 交付文件清单（scratch/stage228_kit/）

- `README.md`、`inputs/Stage228_Input_Sources.json`
- `tools/stage228_restore.py`、`tools/test_stage228_tools.py`
- `analysis/stage228/Stage228_Progress_Report.md`（本文件）
- `analysis/stage228/Stage228_Source_Index.csv`（38 行）
- `analysis/stage228/Stage228_Pause_Resume_Call_Map.csv`（53 行）
- `analysis/stage228/Stage228_State_Call_Facts.csv`（10 行）
- `analysis/stage228/Stage228_Machine_Summary.json`
- `analysis/stage228/Stage228_Test_Results.json`
- `restored/methods/gameplay/`（35 个 `.method.js`）
- `restored/methods/reconnect_extra/`（2 个 `.method.js`）
- `restored/methods/playback/`（1 个 `.method.js`）
