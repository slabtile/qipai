# DDZ Stage228 — 玩法层暂停/恢复调用方全量还原 Kit

本 kit 为 Stage228 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–227 原始资料**的前提下，
把 Stage227 剩余的全部**分发器状态通道调用方法**（`Pause`/`PauseForTime`/`PauseForever`/`Resume`/`IsPauseBy`/`IsPaused`/
`HasPendingHoldableMsg`/`ForceResume`/`GetActivePauseReasonsStr`/`OnLeaveRoom` 的 `.c.Instance.` 外部调用）从索引推进到**源码级还原**，
并闭合重连/离房/回放的三个补充方法。**全部别名解析调用点至此均已切片还原**（17 `Pause` + 28 `Resume` + 4 `PauseForTime` + 6 `PauseForever` +
9 `IsPauseBy` + 5 `IsPaused` + 1 `HasPendingHoldableMsg` + 3 `ForceResume` + 1 `GetActivePauseReasonsStr` + 1 `OnLeaveRoom`）。

- **gameplay（35 个，19,613B）**：
  - 出牌管线持有/释放：`80630 HoldMessageOp.execute` → `Pause(GiveCardPipelineHold=364)`；`80630 ReleaseMessageOp.execute` → `IsPauseBy+Resume(364)`；
    `23427 safeReleaseMessageQueue` 同配对；`36050 WaitForAnimationOp.execute` 以 `a.resolveHoldReason(this.slotName)` 动态原因 `IsPauseBy(c)` 门控等待。
  - 发牌/插牌/牌型动画：`73544`（dispose + OnEventDealCard/OnEventDealOneCard/OnEventDealOneCardToAllSerially → `DealCardAnim=20`）、
    `74326 BeforeAnim/ResumeMsg`（`GiveCardAnim=30`，Pause 带 8e3 ms 超时回调）、`48755 PlayCardTypeAnim`（`GiveCardAnim=30`）、
    `43092 PlayInsertSelf`（`BottomCardInsertHandAnim=21`）。
  - 结算/多倍/排序/百搭/旋转/快跑等 UI 动画：`6874`（`BeforeOrderResult=23`、`OnOrderResult=39`、`OrderResult=24`）、
    `62995`（`OnNotifySelectBeneathResult=27`）、`630`（`MultiUpEnd=22`）、`11557`（`DelayShowWildCard=1`）、`38927`（`MultiUpAnim=34`，3e3）、
    `82602`（`BottomCardsRotationAnim=36`，3e3）、`63415`/`77073`（`RunFastOrderAnim=28`）、`21920 OnEventTSDKStartGame`（`MjpGameStart=92`，按动画时长）。
  - 场景/入房/引导加载：`16155 EnterRoomSuccessImpl` 与 `86939 InitCommonSettings`（`LoadStageResDownload=372`）、
    `29820 OnEventStageAssetsReady`（`TransitionAni=32`）、`95795 OnEventPreEnterRoom/FinishWaitForUserEnter`（`InRoomLoadAvatar=35`）。
  - `ForceResume` 全部 3 个调用方：`69641 SendGameSoMsg`（`"PbGameSvrSimulatorBase SendGameSoMsg"`，需 `m_bSendMsgWithForceResume`）、
    `16155 LeaveRoomForChangeScene`（`"ServiceRoomHelper.LeaveRoom"`）、`84129 UILeaveRoomHoldService`（`"UILeaveRoomHoldService"`）。
  - 状态探针：`70327 OnGiveCardTimeupCommon`（`IsPaused() && HasPendingHoldableMsg() && IsFightMode(...)` 时跳过超时处理并输出 `GetActivePauseReasonsStr()`）。
- **reconnect_extra（2 个，2,579B）**：`25143 OnEnterRoomByQuickEnd`（2,305B；`m_sceneIdIfLockState=!1`、`m_pendingReconnectLoginAction=null`、emit 25004）；
  `43213 LeaveRoom`（274B；`u.c.Instance.OnLeaveRoom()`，结果 `123070027` 时 `InGameListener.OnLeaveRoomEnd(0,null)`）。
- **playback（1 个，918B）**：`65533 Next`（回放 `Next()`：`!IsPaused()||最后一条` → `super.Next()`；否则设置 `m_bSendMsgWithForceResume=!0`、
  `resumeEvent()`、必要时 `this.Resume()`）。
- **调用映射表**（`Stage228_Pause_Resume_Call_Map.csv`，53 行 = 52 条 dispatcher 调用 + 1 条 state_clear）：自动按模块别名解析
  `.c.Instance.<channel>(arg0)` 并把 `X.n.<Reason>` 映射到 67313 原因枚举值；涉及 17 个不同的字面量原因
  （`DealCardAnim=20`×7、`GiveCardPipelineHold=364`×5、`GiveCardAnim=30`×5、`RunFastOrderAnim=28`×4、`BottomCardInsertHandAnim=21`×2、
  `MultiUpEnd=22`×2、`OrderResult=24`×2、`DelayShowWildCard=1`×2、`LoadStageResDownload=372`×2、`InRoomLoadAvatar=35`×2、`MultiUpAnim=34`×2、
  `BottomCardsRotationAnim=36`×2、`BeforeOrderResult=23`×1、`OnOrderResult=39`×1、`OnNotifySelectBeneathResult=27`×1、`TransitionAni=32`×1、`MjpGameStart=92`×1）。
- **修正**：Stage227 报告称状态通道剩余 43 个方法；实际 49 个唯一方法中 14 个已在前阶段还原（Stage224 1 + Stage226 5 + Stage227 8），剩余 **35** 个，本阶段全部还原（另加 3 个补充方法）。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage228_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage228/   Stage228_Progress_Report.md / Stage228_Source_Index.csv / Stage228_Pause_Resume_Call_Map.csv
                     Stage228_State_Call_Facts.csv / Stage228_Machine_Summary.json / Stage228_Test_Results.json
restored/methods/    gameplay/ 35 个；reconnect_extra/ 2 个；playback/ 1 个
inputs/              Stage228_Input_Sources.json
tools/               stage228_restore.py、test_stage228_tools.py
```

## 工具用法

```bash
python tools/stage228_restore.py
python tools/test_stage228_tools.py --out analysis/stage228/Stage228_Test_Results.json
```

## 关键数字

- 还原 **38 个切片 / 23,110 字节**：gameplay 35（19,613B）+ reconnect_extra 2（2,579B）+ playback 1（918B）；全部 `node --check` 通过。
- 调用映射 53 行（52 调用 + 1 state_clear），按通道：`Pause=16, Resume=19, PauseForTime=4, IsPauseBy=4, IsPaused=3, HasPendingHoldableMsg=1, ForceResume=3, GetActivePauseReasonsStr=1, OnLeaveRoom=1`。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、出牌管线与动画调用方、ForceResume/状态探针、调用映射与原因枚举、全量覆盖核对、事实计数、旧阶段哨兵未变）。
