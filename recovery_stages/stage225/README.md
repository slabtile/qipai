# DDZ Stage225 — AsyncLoad 动态事件生产者与分发器源码还原 Kit

本 kit 为 Stage225 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–224 原始资料**的前提下，
对 Stage223/Stage224 已锁定的 109076 / 3713 两个 AsyncLoad 依赖事件，做**生产者侧与分发器侧的源码级还原**：

- 109076 网络来源：TSDK 房间回调 `OnRoomNotify`（module 25143）解析 `RoomNotify.GameEvent[]`，`EventID==5` → `OnGameStart`
  → `Oe.c.Instance.OnGameSvrMsg(109076, GameEvent, undefined)`（`Oe = t(67313)`，直接进 GameSvrMsgDispatcher）。
- 109076 本地模拟器来源：module **97711**（`NotifyGameStart(){this.NotifySimpleRoomEvent(5)}`；构造
  `GameEvent{EventID:5, PlayerID:-1, RoomID, TableID, SeatID:-1}` 后经 `NotifyRoomEvent` 编码回 `OnRoomNotify`）。
- 3713 网络来源：module 67313 `OnGameSOMsg`（Type 888 PurePB，`op.$case` = 3713）→ `SOMsgType2EventID(3713)=3713`（module 73034）
  → `OnGameSvrMsg(3713, value, Eno)`。
- 分发与切分：`OnGameSvrMsg` → `SplitGameSvrMsgIfNeed`（查 `m_eventSplitMap[r]`，对每个 id 调 `OnGameSvrMsgInternal`）
  → 入队 `m_msgList`/`m_nonHoldMsgList` → `DispatchMsg` 里 `emit(evtID, msg, errNo)`；`IsPaused()` 时暂停派发。
  `m_eventSplitMap[109076]=[331048,109076]`、`[3713]=[331049,3713]` 由 module 7639 `addSplitMsgs` 在 `SetLoadDefs` 时
  通过 `AddSplitMsg` 运行时注册；`InitEventSplitMap` 只预注册 `[109089,109090]` 的 8 个别名。
- 门控配合：`PauseForever(LoadGameRes=144)` 断言允许原因含 `LoadGameRes`；`Resume(144)` → `ResumeInner(144,0)`。
- 另外还原 module 91958 `GetStageEntriesByNameAfterAllModuleLoaded`（读取 `u.AsyncLoadDefs`）。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage225_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage225/   Stage225_Progress_Report.md / Stage225_Source_Index.csv / Stage225_Producer_Chain.csv
                     Stage225_Machine_Summary.json / Stage225_Test_Results.json
restored/modules/    5 个完整模块（25143 / 97711 / 67313 / 73034 / 91958）
restored/methods/    producers/ dispatcher/ modulebase/ 共 24 个方法切片
inputs/              Stage225_Input_Sources.json
tools/               stage225_restore.py、test_stage225_tools.py
```

## 工具用法

```bash
python tools/stage225_restore.py
python tools/test_stage225_tools.py --out analysis/stage225/Stage225_Test_Results.json
```

## 关键数字

- 还原 **29 个切片 / 68,577 字节**：模块 5（59,836B）+ 方法 24（8,741B）；全部 `node --check` 通过。
- 自测 **8/8 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、109076 生产者、3713 分发/切分、91958 读取、旧阶段哨兵未变）。
- 纠正 Stage223 一处模块归属：本地模拟器 `NotifySimpleRoomEvent(5)` 字面实现位于 **module 97711**（module 21920 仅 `t(97711)` 导入并再导出为 `LeisurePbGameSvrSimulator`）。
