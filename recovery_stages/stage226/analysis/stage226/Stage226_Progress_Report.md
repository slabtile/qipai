# Stage226 阶段报告：分发器辅助链源码还原（PAUSE_FOREVER 常量 / GameEvent 编解码 / OtherInfo / 白名单与恢复调用方）

## 0. 阶段范围与约束

**目标**：承接 Stage225（`GameSvrMsgDispatcher` 67313 分发/切分/暂停主链），把分发器运行所需的**辅助链**从索引推进到**源码级还原**：
`PAUSE_FOREVER` 常量取值与来源、`RoomNotify`/`GameEvent`/`OtherInfo` 编解码函数、`AddNonHoldMsgWhitelist`/`RemoveNonHoldMsgWhitelist` 与
`TryDispatchMsgSync` 的全部静态调用方，以及 Stage225 遗留的 `AddSplitMsgHandler`/`OnSplitMsg` 等辅助事实的精确计数。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）与基线 wxapkg 哈希；复用 Stage224 只读切片辅助函数。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–225 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；本报告中的语义说明为静态分析注记。

## 1. 还原方法与产物

- 切片：通用 webpack 模块表正则 `(\d+):function\([^)]*\)\{` 建立模块区间；类方法用「包含调用点的最小 `name(args){...}` 定义」定位并 `match_brace` 配对；
  模块内顶层函数用 `function <name>(` 定位参数表闭合后首个 `{` 再配对。
- 校验：20 个 `.js` 切片逐一 `node --check` 通过（模块包入 `const __M = {...};`，方法包入 `class __C {...}`，函数原样）；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| 模块（module） | 2 | 1,356 | core 1584（OtherInfo 编解码 881B）+ Framework 69584（数值常量表 475B） |
| 函数（function） | 7 | 2,232 | module 22036 编解码：Ke 99 / rt 183 / ne 42 / Ge 365 / $e 50 / ut 559 / Re 934 |
| 调用方方法（caller_method） | 11 | 3,864 | 白名单 7（1,558B）+ 恢复 4（2,306B） |
| **合计** | **20** | **7,452** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage226_Source_Index.csv`） |

模块与函数清单：

| module | 包 | 符号 | 偏移 [start, end) | 长度 | 备注 |
|---|---|---|---|---:|---|
| 1584 | core | OtherInfo 元素编解码 | 3445267–3446148 | 881 | 导出 `NF/OX/SI/aM`；`G=t(1584)` 于 22036 |
| 69584 | Framework | `G.mm` 数值常量表 | 214756–215231 | 475 | `G.mm=2147483647`（PAUSE_FOREVER） |
| 22036 | core | `Ke`（GameEvent 默认） | 3209024–3209123 | 99 | 7 字段默认值 |
| 22036 | core | `ne`（导出 `o3l`） | 3209123–3209165 | 42 | `Ge({})` |
| 22036 | core | `Ge`（GameEvent 规范化） | 3209165–3209530 | 365 | 缺省 0；`OtherInfo.map(G.NF)` |
| 22036 | core | `$e`（RoomNotify 默认） | 3209530–3209580 | 50 | `{GameEventNum:0,GameEvent:[]}` |
| 22036 | core | `ut`（导出 `GpH`） | 3209580–3210139 | 559 | RoomNotify 编码 |
| 22036 | core | `Re`（导出 `Kfd`） | 3210139–3211073 | 934 | RoomNotify 解码 |
| 22036 | core | `rt`（导出 `kTo`） | 3211073–3211256 | 183 | RoomNotify 创建 |

调用方方法清单：

| module | 方法 | 包含调用 | 偏移 | 长度 |
|---|---|---|---|---:|
| 82924 | `RequestStartGame` | `AddNonHoldMsgWhitelist(109084,!1)` + `RemoveNonHoldMsgWhitelist(109084)` | 46740–47442 | 702 |
| 52549 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(67,!0)` | 213015–213087 | 72 |
| 45058 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(2300,!0)` | 256177–256251 | 74 |
| 13288 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(109088,!1)` | 324101–324225 | 124 |
| 94753 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(64,!0)` | 343713–343785 | 72 |
| 71349 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(109083,!1)` | 466421–466499 | 78 |
| 90 | `OnEventNotifyTrainRoomStatus` | `AddNonHoldMsgWhitelist(2033,!0)` | 708723–709159 | 436 |
| 95795 | `AutoStartGame` | `Resume(d.n.ShowResult)` + `TryDispatchMsgSync()` | 1199134–1200010 | 876 |
| 10656 | `dispose` | `Resume(b.n.ShowResult)` + `TryDispatchMsgSync()` | 1261244–1261412 | 168 |
| 86944 | `dispose` | `Resume(f.n.ShowResult)` + `TryDispatchMsgSync()` | 1262323–1262491 | 168 |
| 4700 | `AutoStartGame` | `Resume(u.n.ShowResult)` + `TryDispatchMsgSync()` | 1708552–1709626 | 1094 |

## 2. PAUSE_FOREVER 常量与暂停语义（闭合 Stage225 D 项）

### 2.1 Framework module 69584

```js
69584:function(q,G,v){v.d(G,{Ah:()=>l,GT:()=>I,Qv:()=>h,ZM:()=>m,at:()=>s,mm:()=>n,rC:()=>A,y$:()=>_});
let A=4294967295,n=2147483647,_=-2147483648,I=32767,s=3402823e32,l=-3402823e32,h=BigInt("0xffffffffffffffff");
class m{static Int2String(y){...}}m.NumStrCacheSize=1e3,m.s_numStrCache=Array(1e3).fill(String.empty)},
```

- 导出别名与数值：`mm=n=2147483647`（int32 上限）、`rC=A=4294967295`（uint32 上限）、`y$=_=-2147483648`（int32 下限）、
  `GT=I=32767`（int16 上限）、`at=s=3402823e32` / `Ah=l=-3402823e32`（float32 上下限）、`Qv=h=BigInt("0xffffffffffffffff")`（uint64 上限）、`ZM=m`（`Int2String` 缓存类）。
- module 67313 头部 `G=t(69584)`，尾部 `u.Instance=new u,u.PAUSE_FOREVER=G.mm`（即 `PAUSE_FOREVER=2147483647`）。

### 2.2 常量在分发器暂停链中的作用（module 67313，Stage225 已还原方法 + 本阶段补注）

```js
PauseForTime(o,l,d=null){this.PauseInner(o,l,d,!1)}
Pause(o,l=8e3,d=null){this.PauseInner(o,l,d,!0)}
PauseForever(o,l=null){C.u.assert(o==r.ShowResult||o==r.FinaResult||...||o==r.LoadGameRes||...),this.Pause(o,u.PAUSE_FOREVER,l)}
PauseInner(o,l,d,c){ ... this.m_holdDict.set(o,{Item1:g,Item2:d});
  if(l>=0&&l<u.PAUSE_FOREVER){ ... 计时 l ms ... 超时且 v.Item1==g → this.ResumeInner(o,1); if(c) assert(false,...) } }
Resume(o){this.ResumeInner(o,0)}
ResumeInner(o,l){ ... this.m_holdDict.delete(o); d.Item2?.call(d,l) ... }
TryDispatchMsgSync(){this.DispatchMsg()}
```

- 静态推论（A）：`PAUSE_FOREVER=2147483647` 使 `l<u.PAUSE_FOREVER` 为假 → `PauseForever` 不挂超时，保持原因直到显式 `Resume(reason)`
  （回调以 `l=0` 触发；超时路径为 `l=1`）。普通 `Pause(reason)` 默认 `l=8e3` ms，会挂超时保险。
- `PauseForever` 允许的 reason 列表（原文）含 `LoadGameRes`——即 Stage225/Stage222 P3 中 7639 门控使用的暂停原因；`ShowResult` 也在列表内（见 §5 恢复调用方）。

## 3. RoomNotify / GameEvent / OtherInfo 编解码（module 22036 + module 1584）

- **默认值**：`Ke()` → `{EventID:0,PlayerID:0,RoomID:0,TableID:0,SeatID:0,OtherInfoNum:0,OtherInfo:[]}`；
  `$e()` → `{GameEventNum:0,GameEvent:[]}`。
- **创建/规范化**：`rt`（`kTo`）→ `($e()).GameEventNum=he.GameEventNum??0, GameEvent=(he.GameEvent?.map(J=>Ge(J)))||[]`；
  `ne`（`o3l`）→ `Ge(Pt!=null?Pt:{})`；`Ge` 对 7 字段逐一 `??0`，`OtherInfo` 逐元素 `(0,G.NF)(At)`（`G=t(1584)`）。
- **编码 `ut`（`GpH`）**：若 `GameEventNum!==0` 写 `uint32(8).int32(...)`；对每个 `GameEvent` 写 `uint32(18).fork()` 子消息：
  `EventID`→tag 8、`PlayerID`→16、`RoomID`→24、`TableID`→32、`SeatID`→40、`OtherInfoNum`→48（均 `int32`），`OtherInfo` 元素 `(0,G.aM)(J,re.uint32(58).fork())`；末尾 `ldelim()`。
- **解码 `Re`（`Kfd`）**：对 RoomNotify 循环 `uint32()` → `case 1`（tag 8）`GameEventNum=O.int32()`；`case 2`（tag 18）`GameEvent.push(子解码)`；
  子解码用 `Ke()`，`case 1..6`（tag 8/16/24/32/40/48）逐字段 `int32()`，`case 7`（tag 58）`OtherInfo.push((0,G.SI)(Mt,Mt.uint32()))`；未知 wire type 走 `skipType`。
- **字段号↔wire tag**：`EventID=1/8`、`PlayerID=2/16`、`RoomID=3/24`、`TableID=4/32`、`SeatID=5/40`、`OtherInfoNum=6/48`、`OtherInfo=7/58`。
  与 Stage223/225 中 `OnRoomNotify` 按 `GameEvent[]` 遍历、`EventID==5` 进入 `OnGameStart` 的路径一致。
- **OtherInfo 元素（module 1584，881B，`G=t(1584)` 于 22036）**：导出 `NF`（规范化 `f`）、`OX`（默认值 `b`）、`SI`（解码 `D`）、`aM`（编码 `G`）。
  默认 `y()` → `{Type:0,Len:0,Value:void 0}`；编码 `aM`：`Type` tag 8、`Len` tag 16、`Value` tag 26 fork（`(0,C.gMK)`）；
  解码 `SI`：`case 1`（tag 8）`Type`、`case 2`（tag 16）`Len`、`case 3`（tag 26）`Value=(0,C.kCg)(r,r.uint32())`；
  规范化 `NF`：`Type/Len ?? 0`、`Value` 非 null 时 `(0,C.V4p)(Value)`（`C=t(65333)`）。`OtherInfo` wire 字段 = `Type(1/8)/Len(2/16)/Value(3/26)`。
- **未还原**：module 65333 的 `Value` 编解码辅助（`gMK`/`kCg`/`V4p`）；模块 22036 其余内容（42.5KB）未整体还原。

## 4. 白名单调用方（AddNonHoldMsgWhitelist / RemoveNonHoldMsgWhitelist）

| module | 方法 | 调用原文 | 触发上下文（静态） |
|---|---|---|---|
| 82924 | `RequestStartGame` | `AddNonHoldMsgWhitelist(109084,!1)`；`RemoveNonHoldMsgWhitelist(109084)` | 播放/Trial 场景券拦截：`Pause(c)` → `AddNonHoldMsgWhitelist(109084,!1)` → `WaitTime(2.65s)` 回调 `RemoveNonHoldMsgWhitelist(109084)` + `Reset(g)` + `RequestStartGame(...)` |
| 52549 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(67,!0)` | 进房成功事件 |
| 45058 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(2300,!0)` | 进房成功事件 |
| 13288 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(109088,!1)` | 仅 `Simulator.IsNewSimulator` 时 |
| 94753 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(64,!0)` | 进房成功事件 |
| 71349 | `OnEventEnterRoomSuccess` | `AddNonHoldMsgWhitelist(109083,!1)` | 进房成功事件 |
| 90 | `OnEventNotifyTrainRoomStatus` | `AddNonHoldMsgWhitelist(2033,!0)` | `IsTrainRoom!=0` 时；随后处理 `HasPassTrain`/`MoneyForALLPlayers` |

- 合计：定义 1（67313）+ 调用 8 处 = 8；`RemoveNonHoldMsgWhitelist(` 仅在 `82924_RequestStartGame` 内 1 处；外部 `AddNonHoldMsgWhitelist` 调用方方法 7 个。
- 与 67313 `OnGameSvrMsgInternal` 的 `m_nonHoldMsgWhitelist` 对应：进入白名单的事件走 `m_nonHoldMsgList`，`DispatchNonHoldMsg()` 在暂停时仍可派发（Stage225 已还原）。
- **未确定**：第二参数（`!0`/`!1`）的语义（疑似“是否常驻/是否移除旧项”）无静态定义可证（D）。

## 5. TryDispatchMsgSync 调用方（跨阶段结果恢复）

| module | 方法 | 关键原文（节选） | 条件 |
|---|---|---|---|
| 95795 | `AutoStartGame` | `if(this.m_autoStart==4&&k.Kv.IsPauseMsgCrossStageGameResult){d.c.Instance.Resume(d.n.ShowResult),this.m_autoStart=0,d.c.Instance.TryDispatchMsgSync();return}` | `m_autoStart!=0 && !ShouldHoldAutoStart()` 内 |
| 4700 | `AutoStartGame` | `if(this.m_autoStart==4&&d.Kv.IsPauseMsgCrossStageGameResult){u.c.Instance.Resume(u.n.ShowResult),this.m_autoStart=0,u.c.Instance.TryDispatchMsgSync();return}` | `m_autoStart!=0` 内 |
| 10656 | `dispose` | `h.Kv.IsPauseMsgCrossStageGameResult||(b.c.Instance.Resume(b.n.ShowResult),b.c.Instance.TryDispatchMsgSync(),m.A.ReleaseOthersAvatarIfLeave()),super.dispose()` | 非跨阶段暂停状态时 |
| 86944 | `dispose` | `h.Kv.IsPauseMsgCrossStageGameResult||(f.c.Instance.Resume(f.n.ShowResult),f.c.Instance.TryDispatchMsgSync(),m.A.ReleaseOthersAvatarIfLeave()),super.dispose()` | 非跨阶段暂停状态时 |

- 静态链：`Resume(ShowResult)` 移除 `ShowResult` 原因的 hold 并触发其回调 → `TryDispatchMsgSync(){this.DispatchMsg()}` 立刻尝试清空 `m_msgList`（`DispatchMsg` 在 `IsPaused()` 为真或 `m_isDispatching` 时不动，Stage225 原文）。
- `AutoStartGame` 两个模块都在 `m_autoStart==4 && IsPauseMsgCrossStageGameResult` 时执行上述恢复；其它 `m_autoStart` 值走 `DoStartGameRequest`（不在本阶段语义范围）。
- **未确定**：`IsPauseMsgCrossStageGameResult` 的置位方与 `ShowResult` 暂停方（下一步候选，D）。

## 6. 分发器辅助事实（`Stage226_Dispatcher_Aux_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | `PAUSE_FOREVER / G.mm` | 2147483647 | Framework 69584 `mm:()=>n, n=2147483647`；67313 `u.PAUSE_FOREVER=G.mm` |
| F-02 | `AddSplitMsg(` | 10 | core：定义 1（67313）+ `InitEventSplitMap` 8 调用 + module 7639 `addSplitMsgs` 1 调用 → 无其它注册者 |
| F-03 | `AddSplitMsgHandler(` | 1 | 仅 67313 定义 → `m_listGameSvrMsgSplitHandler` 静态上无注册者 |
| F-04 | `OnSplitMsg(` | refs=1, impls=0 | 唯一调用点在 67313 `SplitGameSvrMsgIfNeed`，全 core 无 `OnSplitMsg(...){` 实现 → 死分支 |
| F-05 | `AddNonHoldMsgWhitelist(` | 8 | 定义 1（67313）+ 7 个调用方方法（§4） |
| F-06 | `SetReconnectSvrMsgAction(` | 2 | 定义 1（67313）+ 1 调用 25143 `TryDealOrCacheLoginGameSvrRspInfo`（Stage225 模块已包含） |
| F-07 | `TryDispatchMsgSync(` | 5 | 定义 1（67313）+ 4 个调用方方法（§5） |
| F-08 | GameEvent wire fields | 7 | Ge/ut/Re：EventID(1)/PlayerID(2)/RoomID(3)/TableID(4)/SeatID(5)/OtherInfoNum(6)/OtherInfo(7) |
| F-09 | RoomNotify payload builders | kTo=rt, o3l=ne | 97711 `NotifySimpleRoomEvent`：`n=(0,G.kTo)(); u=(0,G.o3l)(); u.EventID=Number(r),PlayerID=-1,RoomID,TableID,SeatID=-1` |
| F-10 | OtherInfo wire fields | Type(1/8), Len(2/16), Value(3/26) | module 1584（`G=t(1584)` 于 22036）：aM 编码 / SI 解码 / NF 规范化 / OX 默认；Value 经 module 65333 `gMK/kCg/V4p` |

- 以上计数仅统计 core 包 `_-1565087784_482/src/Unity/ModuleInGameBase/game.js`（module 1584 同在该文件）；Framework 69584 位于另一个包，单独切片，不参与上述计数。

## 7. 证据等级

- **A 静态源码（本阶段新增）**：2 模块（1,356B）+ 7 函数（2,232B）+ 11 调用方方法（3,864B），全部偏移精确、`node --check` 通过；`G.mm=2147483647`、`Pause/PauseForever/PauseInner/ResumeInner/TryDispatchMsgSync` 原文、`Ke/rt/ne/Ge/$e/ut/Re` 原文、`OtherInfo` 编解码（module 1584）原文、7 白名单与 4 恢复调用方均为原文切片。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录（未新增采集）；未观测白名单事件实际派发、`TryDispatchMsgSync` 实际清队或 `PauseForever/Resume` 实际切换。
- **C 交叉印证**：`PAUSE_FOREVER` 数值与 `PauseInner` 计时分支逻辑自洽；`LoadGameRes` 在 `PauseForever` 断言列表且是 7639 门控原因（Stage224/225）；`ShowResult` 在断言列表且被 §5 的 4 个恢复调用方 `Resume(ShowResult)`。
- **D 未确定**：白名单第二参数语义；`IsPauseMsgCrossStageGameResult` 与 `ShowResult` 暂停的置位/发起方；module 65333 的 `Value` 编解码（`gMK/kCg/V4p`）与其它模块 22036 导出；`TryDispatchMsgSync` 之外的重连回放细节；运行时暂停/恢复实际发生。

## 8. 自测结果

`tools/test_stage226_tools.py` → `Stage226_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg / Framework JS 哈希与基线一致（Framework `6e4636e1…0fa115`）。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：20 个切片逐一与源 `[start:end)`、字节长度、SHA-256 相等。
4. `restored_js_syntax_valid`：20 个 `.js` 切片 `node --check` 全部通过。
5. `pause_forever_constant_restored`：69584 含 `mm:()=>n`/`n=2147483647`/`rC:()=>A`/`A=4294967295`/`y$:()=>_`；core 67313 含 `G=t(69584)`、`u.PAUSE_FOREVER=G.mm`；`PauseInner` 含 `l>=0&&l<u.PAUSE_FOREVER`。
6. `game_event_room_notify_codec_restored`：Ke 原文全等；Ge 含 7 字段 `he.<F>=`、`Ke()`、`map(At=>(0,G.NF)(At))`；$e 原文全等；kTo 含 `$e()`/`Ge(J)`；o3l 原文全等；ut 含 tag 8/18 与子消息 8/16/24/32/40/48/58；Re 含 RoomNotify case 1/2 与 GameEvent case 1..7、`(0,G.SI)(Mt,Mt.uint32())`；module 1584 含 `NF/OX/SI/aM` 导出、tag 8/16/26 编解码与 `(0,C.gMK)/(0,C.kCg)/(0,C.V4p)`。
7. `whitelist_callers_restored`：7 个方法均含对应 `AddNonHoldMsgWhitelist(<id>,<bool>)`；`RemoveNonHoldMsgWhitelist(109084)` 仅在 `82924_RequestStartGame` 内出现 1 次。
8. `resume_callers_restored`：95795/4700 `AutoStartGame` 含 `IsPauseMsgCrossStageGameResult`、`Resume(<x>.n.ShowResult)`、`TryDispatchMsgSync()`、`DoStartGameRequest`；10656/86944 `dispose` 含 `IsPauseMsgCrossStageGameResult||(`、`<x>.c.Instance.Resume(<x>.n.ShowResult)`、`TryDispatchMsgSync()`、`ReleaseOthersAvatarIfLeave()`、`super.dispose()`。
9. `dispatcher_aux_facts_counted`：F-01..F-10 与 core 实测计数一致（10 / 1 / refs=1,impls=0 / 8 / 2 / 5），F-10 为 OtherInfo wire 字段。
10. `previous_stage_sentinels_unchanged`：Stage222 P3、Stage223 报告、Stage224 报告/索引、Stage225 报告/索引哈希不变。

## 9. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage225 | Stage226 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 95% | 14.25% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 55% | 60% | 12.00% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 25% | 28% | 5.60% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 62.25% | — | **63.85%** |

- 说明：Stage226 把 C 提高 5 个百分点（GameEvent/RoomNotify/OtherInfo 编解码与白名单/恢复调用方源码还原），D 提高 3 个百分点（payload 字段级语义与恢复条件）；
  数值为工程范围加权估算，非字节级源码恢复率或最终交付率。

## 10. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `PauseForever(LoadGameRes)`/`Resume` 实际切换、`m_msgList` 顺序、白名单事件是否在暂停期间仍派发；当前仅静态源码与 P3 注册瞬间。
2. **`ShowResult` / `IsPauseMsgCrossStageGameResult` 置位方**：4 个恢复调用方的上游暂停发起者与 `m_isLeavingRoom` / 跨阶段场景切换链。
3. **`OtherInfo.Value` 编解码**：module 65333 导出 `gMK`/`kCg`/`V4p` 及 `OtherInfo` 的消费方（`OnRoomNotify` 其它 case 的 TLV 解析）。
4. **`OnRoomNotify` 其它 `GameEvent.EventID` case**：本阶段仅闭合 case 5 与编解码；其余事件号语义未逐一还原。
5. **`m_onSvrReconnectInfoAction` / `SetReconnectSvrMsgAction`**：`DispatchMsg` 中重连回调处理原文已在 67313，但设置方（25143 `TryDealOrCacheLoginGameSvrRspInfo`）与运行时回放未验证。
6. **Stage217/219/211/215-216 缺口与 183 无监听事件**：沿用 Stage223 未决清单。
7. **归档**：本阶段产物按 Stage220–225 结构上传 GitHub（`recovery_stages/stage226/` + `analysis/stage226/` 镜像）。

## 11. 交付文件清单（scratch/stage226_kit/）

- `README.md`、`inputs/Stage226_Input_Sources.json`
- `tools/stage226_restore.py`、`tools/test_stage226_tools.py`
- `analysis/stage226/Stage226_Progress_Report.md`（本文件）
- `analysis/stage226/Stage226_Source_Index.csv`（20 行）
- `analysis/stage226/Stage226_Dispatcher_Aux_Facts.csv`（10 行）
- `analysis/stage226/Stage226_Machine_Summary.json`
- `analysis/stage226/Stage226_Test_Results.json`
- `restored/modules/module_1584_OtherInfoCodec.module.js`
- `restored/modules/module_69584_FrameworkConstants.module.js`
- `restored/functions/codec/`（7 个 `.function.js`）
- `restored/methods/whitelist/AddNonHoldMsgWhitelist/`（7 个 `.method.js`）
- `restored/methods/resume/TryDispatchMsgSync/`（4 个 `.method.js`）
