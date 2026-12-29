# Stage225 阶段报告：AsyncLoad 动态事件生产者与分发器源码还原（109076 / 3713）

## 0. 阶段范围与约束

**目标**：承接 Stage222（P3 真实采集 `SetLoadDefs`）、Stage223（3713/109076 动态事件语义与消费者深度还原）与
Stage224（109076 16 监听器 / 门控 / CardWidgetResLoadTasks / Newbie 3713 发射点 / SetLoadDefs 调用方静态追踪），
把 **生产者侧与分发器侧**从索引/行表推进到**源码级还原**，闭合“事件如何进入分发器、如何被 split、如何 emit”的静态链路。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）与基线 wxapkg 哈希；复用 Stage224 只读切片辅助函数。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–224 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；本报告中的语义说明为静态分析注记。

## 1. 还原方法与产物

- 切片：通用 webpack 模块表正则 `(\d+):function\([^)]*\)\{` 建立模块区间；方法用 `name(args){` + 括号扫描器定位配对 `}`。
- 校验：29 个 `.js` 切片逐一 `node --check` 通过；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| 模块（module） | 5 | 59,836 | 25143 (21,288) / 67313 (28,555) / 97711 (4,260) / 73034 (2,991) / 91958 (2,742) |
| 方法（method） | 24 | 8,741 | producers 6 / dispatcher 17 / modulebase 1 |
| **合计** | **29** | **68,577** | 全部带起始/结束偏移与 SHA-256 |

模块清单（详细 SHA-256 见 `Stage225_Source_Index.csv`）：

| module | 包 | 符号 | 偏移 [start, end) | 长度 | 备注 |
|---|---|---|---|---:|---|
| 25143 | `_-1565087784_482` | TSDKInGameRoomHandler | 646805–667971 | 21288 | `OnRoomNotify` → case 5 → `OnGameStart` |
| 97711 | `_-1565087784_482` | GameSvrSimulator | 553410–557670 | 4260 | 本地模拟器；`NotifyRoomEvent` / `NotifyGameStart` / `NotifySimpleRoomEvent` |
| 67313 | `_-1565087784_482` | GameSvrMsgDispatcher | 524943–553410 | 28555 | split map + 分发队列 + Pause/Resume |
| 73034 | `_-1565087784_482` | GameSvrMsgHelpers | 12970–15961 | 2991 | `SOMsgType2EventID`（恒等映射，断言 `< 1e4`） |
| 91958 | `_-2103025393_482` | StageEntriesBuilder | 552713–555455 | 2742 | `GetStageEntriesByNameAfterAllModuleLoaded` 读取 `u.AsyncLoadDefs` |

> 边界说明：module 67313 在本阶段以“下一模块 97711 起点 553410”为 end（Stage224 的模块表在 67313 后即 97711）；
> 方法与模块文本与 Stage224 的 `module_67313` 同一来源，仅归档目录不同。

## 2. 109076 生产者源码（网络 + 本地模拟器）

### 2.1 网络路径（module 25143）

`register`：`RegisterInGameEvent(){h.xj.Instance.InGameListener=this}`（56B，绑定 TSDK 房间监听）。

`OnRoomNotify(z,Se)`（2,249B，格式化节选，原文单行）：

```js
OnRoomNotify(z,Se){
  ...; if(Se!=null&&Se.byteLength>0){
    let ze=(0,Ge.Kfd)(Se); r.H.LogProtocol(ze);
    for(let de=0;de<ze.GameEventNum;++de){
      let Be=ze.GameEvent[de], Xe=Be.EventID;
      switch(Xe){
        ...
        case 5: this.OnGameStart(z,Be); break;
        ...
      }
    }
  }
}
```

`OnGameStart(z,Se)`（123B，完整原文）：

```js
OnGameStart(z,Se){f.I.Info(`OnGameStart nResult:${z}`,m.j.TSDKServices),z==0&&Oe.c.Instance.OnGameSvrMsg(109076,Se,void 0)}
```

- `Oe = t(67313)`（模块 25143 头部 `Oe=t(67313)`），`Oe.c` 即 `GameSvrMsgDispatcher` 导出 `c`，`Instance` 为单例；
  → **109076 直接进入 module 67313 的 `OnGameSvrMsg`**，随后走 `SplitGameSvrMsgIfNeed`。
- 第 5 个 `GameEvent` 的完整 7 字段 `GameEvent`（module 22036）在 Stage223 已列为 schema；本阶段仅还原调用方消费者 `OnRoomNotify`/`OnGameStart`，
  未重复还原 42KB 的 module 22036。

### 2.2 本地模拟器路径（module 97711）

- 模块头 `t.d(be,{H:()=>f})`，class `f`；`NotifyRoomEvent(r)` 将 `RoomNotify` 编码为字节后回调 `this.EventHandler.OnRoomNotify(0,n)`（与网络路径汇聚到同一个 25143 `OnRoomNotify`）。
- 三个方法（完整原文）：

```js
NotifyRoomEvent(r){let n=(0,G.GpH)(r).finish();this.EventHandler&&this.EventHandler.OnRoomNotify(0,n)}
NotifyGameStart(){this.NotifySimpleRoomEvent(5)}
NotifySimpleRoomEvent(r){let n=(0,G.kTo)(),u=(0,G.o3l)();u.EventID=Number(r),u.PlayerID=-1,u.RoomID=this.RoomID,u.TableID=this.TableID,u.SeatID=-1,n.GameEvent.push(u),n.GameEventNum=n.GameEvent.length,this.NotifyRoomEvent(n)}
```

- **模块归属纠正**：Stage223 trace 中把模拟器标为 `module 21920`；本阶段静态定位显示字面实现位于 **module 97711**
  （module 21920 头部 `we=t(97711)` 并以 `LeisurePbGameSvrSimulator:()=>De.N` 等再次导出，`t(97711)` 在 21920 中偏移约 4011000；
  module 69641 / 30182 也 `t(97711)`）。因此记录“Stage223 的 21920 是聚合导入方，真实实现 97711”。

## 3. 3713 生产者与 GameSvrMsgDispatcher 分发链（module 67313）

### 3.1 PurePB 3713 入口

`OnGameSOMsg(o)`（398B，原文）：

```js
OnGameSOMsg(o){ ...; if(o.Type===888){ ...; let l=o.ValueNew.op.value.op.$case,d=o.Eno;
  this.OnGameSvrMsg(b.u.SOMsgType2EventID(l),o.ValueNew.op.value.op.value,d)}
  else this.OnGameSvrMsg(b.u.SOMsgType2EventID(o.Type),o,void 0)}
```

- `b = t(73034)`；`SOMsgType2EventID(n){return e.u.assert(1e4>Number(n)),n}`（56B，恒等映射，3713→3713）。
- `OnRawGameSOMsg(o)`（452B）：观战视角按 `Adapter.TargetSeatID` 过滤，非旁观或目标席位一致则 `this.OnGameSOMsg(o.GameData)`。两条路径都进入 `OnGameSvrMsg`。

### 3.2 分发器核心方法（完整切片见 `restored/methods/dispatcher/`）

| 方法 | 大小 | 关键行为 |
|---|---:|---|
| `OnGameSvrMsg(o,l,d)` | 88B | `this.SplitGameSvrMsgIfNeed(o,l,d) || this.OnGameSvrMsgInternal(o,l,d)` |
| `SplitGameSvrMsgIfNeed(o,l,d)` | 428B | `g=this.m_eventSplitMap.get(o)`：对 `g` 中每个 id 调 `this.OnGameSvrMsgInternal(g[S],l,d)`；再遍历 `m_listGameSvrMsgSplitHandler` 的 `OnSplitMsg(o,l,d)` 返回项；命中任一即返回 `true` |
| `AddSplitMsg(o,l)` | 78B | `m_eventSplitMap.delete(o); m_eventSplitMap.set(o,l)` |
| `RemoveSplitMsg(o)` | 49B | `m_eventSplitMap.delete(o)`（由 7639 `dispose` 调用） |
| `InitEventSplitMap()` | 262B | `m_eventSplitMap.clear()` 后对 `[109089,109090]` 别名注册 8 组：`4,403,903,802,42,204,1504,2061`；**不包含 109076/3713** |
| `AddSplitMsgHandler` / `RemoveSplitMsgHandler` | 64B / 69B | 额外 `m_listGameSvrMsgSplitHandler` 列表增删 |
| `OnGameSvrMsgInternal(o,l,d)` | 651B | 离房忽略非 109087；`TryRecordMsgAfterReconnect` 或按 `m_nonHoldMsgWhitelist` 分流到 `m_nonHoldMsgList` / `m_msgList`；随后 `DispatchMsg()` + `DispatchNonHoldMsg()` |
| `DispatchMsg()` | 1,288B | 当 `!IsPaused()` 循环取 `m_msgList[0]` 出队：`e.H.Instance.emit(109092,o.evtID); e.H.Instance.emit(o.evtID,o.msg,o.errNo); SpecialHandleGameResult(o.evtID)`；`IsPaused()` 为真时停止并保持队列 |
| `DispatchNonHoldMsg()` | 552B | 非保持队列 `m_nonHoldMsgList` 的同类 emit 循环 |
| `PauseForever(o,l=null)` | 258B | `C.u.assert(o==r.ShowResult||...||o==r.LoadGameRes||..., ...)`；`this.Pause(o,u.PAUSE_FOREVER,l)` |
| `PauseInner` / `Resume` / `ResumeInner` | 758B / 32B / 200B | `m_holdDict` 增删与超时回调；`Resume(o){this.ResumeInner(o,0)}` |

### 3.3 由静态源码闭合的 109076 / 3713 派发链

**109076**：
```
网络: 25143 OnRoomNotify → (GameEvent.EventID==5) → OnGameStart → 67313.OnGameSvrMsg(109076, GameEvent, undefined)
本地: 97711 NotifyGameStart → NotifySimpleRoomEvent(5) → NotifyRoomEvent → EventHandler.OnRoomNotify(0, bytes)
→ 67313.OnGameSvrMsg(109076,...) → SplitGameSvrMsgIfNeed(109076,...)
   → m_eventSplitMap[109076] = [331048, 109076]  （SetLoadDefs 时由 7639 addSplitMsgs → G.c.Instance.AddSplitMsg(r,[n,r]) 注册）
   → OnGameSvrMsgInternal(331048, msg, errNo) 与 OnGameSvrMsgInternal(109076, msg, errNo)
   → m_msgList 入队 → DispatchMsg → emit(109092, evtID); emit(evtID, msg, errNo)
   → 331048: 7639 门控回调 onEvent(331048) → PauseForever(144)/WaitForLoadComplete/Resume(144)
   → 109076: 16 个静态监听器（全部不使用 payload，见 Stage224 切片）
```

**3713**：
```
67313.OnGameSOMsg (Type 888, op.$case=3713) [或 OnRawGameSOMsg → OnGameSOMsg]
→ SOMsgType2EventID(3713)=3713 (73034)
→ 67313.OnGameSvrMsg(3713, op.value, Eno) → SplitGameSvrMsgIfNeed(3713,...)
   → m_eventSplitMap[3713] = [331049, 3713]（运行时由 7639 注册）
   → OnGameSvrMsgInternal(331049,...) 与 OnGameSvrMsgInternal(3713,...) → DispatchMsg emit
   → 331049: 7639 门控回调；3713: 0 个静态 ECenter 监听器
```

**边界的静态确认**：
- 构造 `m_useEvtID=331047`、`T=[109076,3713]` 时，第一个新 source 是 109076 → `n=331048`，第二个 3713 → `n=331049`；与 Stage222 P3 采集
  `generated_split_map`（109076→331048、3713→331049，各 34 资源）一致。EventID 分配顺序与 `OnRoomNotify` 的 case 顺序、`GameEvent[]` 顺序的运行时关系未直接观测（D）。
- `DispatchMsg` 的 `IsPaused()` 检查与 `PauseForever(LoadGameRes=144)`/`Resume(144)` 说明：门控暂停的是分发器队列，并非丢弃消息：未派发消息保存在 `m_msgList`，
  `Resume()` 后继续。此为静态机制解释（A），运行时是否实际暂停/恢复仍需 P 新运行时证据（B）。
- 起点 `emit(109092, evtID)` 为派发前哨事件；p3 未采集（D）。

## 4. 其它还原

- module 91958（ModuleBase）`GetStageEntriesByNameAfterAllModuleLoaded(u,p)`（255B）读取 `u.AsyncLoadDefs`，与 Stage224 的 module 25209
  `AsyncLoadDefs` getter/setter 对应，属于阶段配置入口；该模块整体 2,742B 一并还原。
- `Stage224` 的 `module 86939` 注释仍成立：`new m.h` 是唯一 JS 实例；本阶段新增证据是 `25143` 通过 `Oe=t(67313)` 调分发器单例、`97711` 通过 21920 聚合导出。

## 5. 证据等级

- **A 静态源码（本阶段新增）**：5 模块（59,836B）+ 24 方法（8,741B），全部偏移精确、`node --check` 通过；`OnRoomNotify` case 5、`OnGameStart` `OnGameSvrMsg(109076)`、
  `97711` `NotifySimpleRoomEvent(5)`、`67313` `OnGameSOMsg`/`SplitGameSvrMsgIfNeed`/`DispatchMsg`/`PauseForever`、`73034` `SOMsgType2EventID` 均为原文切片。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录（未新增采集）；P3 中 109076/331048、3713/331049 仅作为 split map 值出现。
- **C 交叉印证**：split map 值（331048/331049）与本阶段还原的“运行时注册 + SplitGameSvrMsgIfNeed 展开”流程一致；`LoadGameRes` 暂停原因与 7639 门控调用一致。
- **D 未确定**：`GameEvent[]` 内多事件顺序与 `m_useEvtID` 分配先后（运行时）、`DispatchMsg` 暂停时队列重入细节、`m_listGameSvrMsgSplitHandler` 运行时注册者、`emit(109092)` 订阅方、`GameEvent` 其余 6 字段的最终用途、`OnGameSvrMsgInternal` 的 `m_nonHoldMsgWhitelist` 动态内容。
- **已纠正（原 D → A）**：本地模拟器实现由 `21920` 归属修正为 `97711`；`InitEventSplitMap` 不预注册 109076/3713（由 7639 运行时 `AddSplitMsg` 注册）。

## 6. 自测结果

`tools/test_stage225_tools.py` → `Stage225_Test_Results.json`：**8/8 通过**。

1. `input_hashes_match_baseline`：核心 JS / wxapkg / ModuleBase JS 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：29 个切片逐一与源 `[start:end)`、字节长度、SHA-256 相等。
4. `restored_js_syntax_valid`：29 个 `.js` 切片包装 `node --check` 全部通过。
5. `109076_producers_restored`：25143 `OnGameStart` 含 `OnGameSvrMsg(109076,Se,void 0)`；`OnRoomNotify` 含 `case 5:this.OnGameStart(z,Be);break`；97711 `NotifySimpleRoomEvent` 构造 `EventID=Number(r)`/`PlayerID=-1`/`SeatID=-1`；`NotifyGameStart` 原文 `NotifySimpleRoomEvent(5)`；`25143` 头部含 `Oe=t(67313)`；21920 含 `t(97711)` 与 `LeisurePbGameSvrSimulator`。
6. `3713_dispatch_and_split_map_restored`：`OnGameSOMsg` 含 `o.Type===888`/`SOMsgType2EventID`；`OnRawGameSOMsg` 回归 `OnGameSOMsg`；`OnGameSvrMsg` 为 `Split || Internal`；`SplitGameSvrMsgIfNeed` 遍历 `m_eventSplitMap.get(o)`；`InitEventSplitMap` 8 组、只含 109089/109090、不含 109076/3713；`DispatchMsg` 含 `emit(o.evtID,o.msg,o.errNo)` 与 `IsPaused()`；`PauseForever` 断言列表含 `r.LoadGameRes`；`73034 SOMsgType2EventID` 原文匹配。
7. `modulebase_async_load_defs_reader_restored`：91958 方法读 `u.AsyncLoadDefs`。
8. `previous_stage_sentinels_unchanged`：Stage222 P3 / Stage223 / Stage224 报告与索引哈希不变。

## 7. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage224 | Stage225 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 95% | 14.25% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 90% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 50% | 55% | 11.00% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 25% | 25% | 5.00% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 60.25% | — | **62.25%** |

- 说明：Stage225 把 B（split/分发/暂停链源码）与 C（两名事件的生产者与分发器源码）各提高约 5 个百分点；数值为工程范围加权估算，非字节级源码恢复率或最终交付率。

## 8. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 109076/3713 实际 `OnGameSvrMsg`/`DispatchMsg` 派发、`IsPaused()` 状态切换、`m_msgList` 顺序、`emit(109092)`；当前仅静态源码与 P3 注册瞬间。
2. **PauseForever/Resume 全链**：`PauseInner` 超时回调 `ResumeInner(o,1)` 的调用方与 `m_holdDict` 多原因叠加语义未验证；`PAUSE_FOREVER` 常量取值与门控关联待查。
3. **GameEvent 字段消费**：`OnRoomNotify` 仅读 `EventID`；其余 6 字段（PlayerID/RoomID/TableID/SeatID/OtherInfoNum/OtherInfo）仅在其他 case 使用（如 case 15/24/25 的 TLV），未逐一还原。
4. **其他 Split 注册者**：`AddSplitMsg` 除 7639 外，`InitEventSplitMap` 之外是否有其他模块调用（如 109089/109090 UI）；`m_listGameSvrMsgSplitHandler` 的运行时注册者。
5. **`m_nonHoldMsgWhitelist` 与 `TryRecordMsgAfterReconnect`**：白名单动态来源与重连回放路径未还原。
6. **Stage217/219/211/215-216 缺口与 183 无监听事件**：沿用 Stage223 未决清单。
7. **归档**：本阶段产物将按 Stage220–225 结构上传 GitHub（`recovery_stages/stage225/` + `analysis/stage225/` 镜像）。

## 9. 交付文件清单（scratch/stage225_kit/）

- `README.md`、`inputs/Stage225_Input_Sources.json`
- `tools/stage225_restore.py`、`tools/test_stage225_tools.py`
- `analysis/stage225/Stage225_Progress_Report.md`（本文件）
- `analysis/stage225/Stage225_Source_Index.csv`（29 行）
- `analysis/stage225/Stage225_Producer_Chain.csv`（12 行）
- `analysis/stage225/Stage225_Machine_Summary.json`
- `analysis/stage225/Stage225_Test_Results.json`
- `restored/modules/`（5 个 `.module.js`）
- `restored/methods/producers/`（6 个）、`restored/methods/dispatcher/`（17 个）、`restored/methods/modulebase/`（1 个）
