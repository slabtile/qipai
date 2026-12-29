# DDZ Stage227 — 暂停/恢复 API 与重连缓存链 Kit

本 kit 为 Stage227 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–226 原始资料**的前提下，
承接 Stage225（67313 分发器主链）与 Stage226（`PAUSE_FOREVER` 常量与恢复调用方），把**暂停状态 API、`PauseForever` 外部调用方
与重连缓存（`m_onSvrReconnectInfoAction` / `m_msgListAfterReconnect` / `m_pendingReconnectLoginAction` / `m_isLeavingRoom`）链**
从静态索引推进到源码级还原：

- 67313 分发器状态 API（13 个方法）：`Reset(reason,l=!0,d=!1)`、`TryRecordMsgAfterReconnect`、`TryDispatchMsgSync(){this.DispatchMsg()}`、
  `PauseForTime`/`Pause`（→ `PauseInner`）、`ForceResume`（回调参数 2 并清空 `m_holdDict`）、`IsPauseBy`/`IsPaused`/`HasPendingHoldableMsg`、
  `GetActivePauseReasonsStr`（`${r[l]}(${l})`）、`SetReconnectSvrMsgAction`（断言 `IsPaused`，写 `m_onSvrReconnectInfoAction`，清 `m_msgListAfterReconnect`）、
  `ClearReconnectSvrMsgAction`、`OnLeaveRoom`（`Reset("OnLeaveRoom",!1)` + `ClearReconnectSvrMsgAction()` + `m_isLeavingRoom=!0`）。
- 25143 重连/场景方法（6 个）：`OnEnterRoomDirectEnd`、`OnGameSvrReconnectInfo`、`OnLeaveRoomEnd`、`OnMainsvrInfo`、
  `OnEnterRoomEnd`（`PauseForever(LoadModuleBySceneID)` + `finally{Resume(...)}` + 延迟 `m_pendingReconnectLoginAction`）、
  `TryDealOrCacheLoginGameSvrRspInfo`（`IsPaused()? IsCurGameStage()? SetReconnectSvrMsgAction(Se): Se()`）。
- `PauseForever` 外部调用方（6 处 / 5 模块，本阶段切 7 个方法；7639 已在 Stage224）：25143 `OnEnterRoomEnd`（`LoadModuleBySceneID=280`）、
  91761 `OnResult`（`ShowResult=25`，由 Stage226 的 4 个 `Resume(ShowResult)` 调用方恢复）、33455 `DoPause`/`DoResume`（`TranningGuide=13`）、
  21920 `PauseServerMsg`/`ResumeServerMsg` 静态与实例各一份（`TranningGuide=13`，`m_msgPaused` 守卫）。
- 暂停原因枚举（67313 头部 `r`/`n`）：379 项（0..378）；关键值 `TranningGuide=13`、`NewbieGuideJJP=12`、`ShowResult=25`、`FinaResult=53`、
  `GuideJL=137`、`LoadGameRes=144`、`PlayMatchVS=149`、`LoadModuleBySceneID=280`；`PauseForever` 断言允许 8 个原因。
- 重连链：`DispatchMsg`（Stage225 原文）在 `!IsPaused()` 时若 `m_onSvrReconnectInfoAction!=null` → 取出置空并 try/catch 执行 →
  回放 `m_msgListAfterReconnect`（逐条 `OnGameSvrMsgInternal`）→ 清空 → 再派发 `m_msgList`。
- 状态事实（`Stage227_Dispatcher_State_Facts.csv`，F-01..F-13）：`PauseForever(` 7（定义 1 + 外部 6）；别名解析调用计数
  `Pause=17, PauseForTime=4, ForceResume=3, Resume=28, IsPauseBy=9, IsPaused=5, HasPendingHoldableMsg=1`；
  `IsPauseMsgCrossStageGameResult` 共 7 处（module 20939 三处默认 `=!1` + 4 个检查点，无 `=!0` 静态赋值）；`SetReconnectSvrMsgAction(` 2；
  `ClearReconnectSvrMsgAction(` 4；`TryRecordMsgAfterReconnect(` 2；`m_isLeavingRoom` 4；`OnLeaveRoom(` 2（定义 + mod43213 调用）；
  `m_pendingReconnectLoginAction` 9（仅 25143）。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage227_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage227/   Stage227_Progress_Report.md / Stage227_Source_Index.csv / Stage227_Pause_Resume_Chain.csv
                     Stage227_Dispatcher_State_Facts.csv / Stage227_Machine_Summary.json / Stage227_Test_Results.json
restored/methods/    dispatcher/ 13 个；reconnect/ 6 个；pause_forever/ 7 个
inputs/              Stage227_Input_Sources.json
tools/               stage227_restore.py、test_stage227_tools.py
```

## 工具用法

```bash
python tools/stage227_restore.py
python tools/test_stage227_tools.py --out analysis/stage227/Stage227_Test_Results.json
```

## 关键数字

- 还原 **26 个切片 / 10,078 字节**：dispatcher 13（1,663B）+ reconnect 6（6,461B）+ pause_forever 7（1,954B）；全部 `node --check` 通过。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、分发器状态 API、重连链、PauseForever 调用方、链路 CSV 一致性、事实计数、旧阶段哨兵未变）。
- 玩法层状态通道调用方共 49 个唯一包含方法（约 27.7KB；其中 6 个文件已在 Stage224/226 还原），剩余 43 个方法（约 24.2KB）列为 Stage228 候选。
