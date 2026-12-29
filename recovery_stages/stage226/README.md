# DDZ Stage226 — 分发器辅助链源码还原 Kit

本 kit 为 Stage226 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–225 原始资料**的前提下，
承接 Stage225 的 `GameSvrMsgDispatcher`（module 67313），把分发器依赖的**常量、payload 编解码与外部调用方**做源码级还原：

- `PAUSE_FOREVER` 常量：Framework **module 69584** 导出 `mm:()=>n`，`n=2147483647`；module 67313 头部 `G=t(69584)`，
  尾部 `u.Instance=new u,u.PAUSE_FOREVER=G.mm`。`PauseForever(o,l=null)` 断言允许的 reason（含 `r.LoadGameRes`）后调用
  `this.Pause(o,u.PAUSE_FOREVER,l)` → `PauseInner(o,2147483647,d,!0)`；`PauseInner` 仅在 `l>=0&&l<u.PAUSE_FOREVER`
  时设置 `l` ms 超时并 `ResumeInner(o,1)`，故 `PAUSE_FOREVER` 走“无超时、等待显式 `Resume(o)`”分支（`ResumeInner(o,0)`）。
- `GameEvent.OtherInfo` 元素编解码：core **module 1584**（881B，`G=t(1584)` 于 22036），导出 `NF`（规范化 `f`）、`OX`（默认值 `b`）、
  `SI`（解码 `D`）、`aM`（编码 `G`）；字段 `Type`(1/tag 8)、`Len`(2/tag 16)、`Value`(3/tag 26，经 module 65333 `gMK/kCg/V4p`)。
- `RoomNotify` / `GameEvent` 编解码（core **module 22036**，7 个函数切片）：
  - `Ke`（GameEvent 默认值 7 字段）、`Ge`（规范化，缺省 0，`OtherInfo.map(G.NF)`）、`ne`（导出 `o3l`，`Ge({})`）；
  - `$e`（RoomNotify 默认 `{GameEventNum:0,GameEvent:[]}`）、`rt`（导出 `kTo`，填充 `GameEventNum` 与 `GameEvent[]`）；
  - `ut`（导出 `GpH`，protobuf 编码：field 1 tag 8 `GameEventNum`，field 2 tag 18 重复 `GameEvent`，内部 tag 8/16/24/32/40/48/58）；
  - `Re`（导出 `Kfd`，对称解码，字段号 1..7 ↔ tag 8/16/24/32/40/48/58）。
- `AddNonHoldMsgWhitelist` / `RemoveNonHoldMsgWhitelist` 调用方（7 个方法）：109084（暂停+2.65s 定时器后移除+Reset）、
  67、2300、109088（仅 `IsNewSimulator`）、64、109083、2033（`OnEventNotifyTrainRoomStatus`，`IsTrainRoom!=0`）。
- `TryDispatchMsgSync` 调用方（4 个方法）：`95795 AutoStartGame` 与 `4700 AutoStartGame`（`m_autoStart==4 && IsPauseMsgCrossStageGameResult`
  → `Resume(ShowResult)` + `TryDispatchMsgSync()`），`10656 dispose` 与 `86944 dispose`（非跨阶段暂停状态时 `Resume(ShowResult)` + `TryDispatchMsgSync()` + `ReleaseOthersAvatarIfLeave()`）。
- 辅助事实（`Stage226_Dispatcher_Aux_Facts.csv`，F-01..F-10）：`AddSplitMsg(` 合计 10（定义 1 + `InitEventSplitMap` 8 + module 7639 1）；
  `AddSplitMsgHandler(` 仅定义 1 处（0 外部调用）；`OnSplitMsg(` refs=1、impls=0（死分支）；`AddNonHoldMsgWhitelist(` 8（定义 1 + 调用方方法 7）；
  `SetReconnectSvrMsgAction(` 2（定义 1 + 25143 1）；`TryDispatchMsgSync(` 5（定义 1 + 调用 4）；`TryDispatchMsgSync(){this.DispatchMsg()}`；
  `OtherInfo` wire 字段 `Type(1/8), Len(2/16), Value(3/26)`（F-10）。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage226_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage226/   Stage226_Progress_Report.md / Stage226_Source_Index.csv / Stage226_Dispatcher_Aux_Facts.csv
                     Stage226_Machine_Summary.json / Stage226_Test_Results.json
restored/modules/    module_1584_OtherInfoCodec.module.js、module_69584_FrameworkConstants.module.js
restored/functions/  codec/ 共 7 个函数切片（Ke/rt/ne/Ge/$e/ut/Re）
restored/methods/    whitelist/AddNonHoldMsgWhitelist/ 7 个；resume/TryDispatchMsgSync/ 4 个
inputs/              Stage226_Input_Sources.json
tools/               stage226_restore.py、test_stage226_tools.py
```

## 工具用法

```bash
python tools/stage226_restore.py
python tools/test_stage226_tools.py --out analysis/stage226/Stage226_Test_Results.json
```

## 关键数字

- 还原 **20 个切片 / 7,452 字节**：模块 2（1,356B）+ 函数 7（2,232B）+ 调用方方法 11（3,864B）；全部 `node --check` 通过。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、PAUSE_FOREVER 常量、GameEvent 编解码与 OtherInfo、白名单调用方、恢复调用方、辅助事实计数、旧阶段哨兵未变）。
- `PAUSE_FOREVER = 2147483647`（int32 上限），来源 Framework module 69584 `mm`；Stage225 报告中“待查”项现已闭合为静态源码（A）。
