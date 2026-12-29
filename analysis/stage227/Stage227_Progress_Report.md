# Stage227 阶段报告：暂停/恢复 API 与重连缓存链源码还原（67313 / 25143 / 91761 / 33455 / 21920）

## 0. 阶段范围与约束

**目标**：承接 Stage225（`GameSvrMsgDispatcher` 67313 分发/切分/暂停主链）与 Stage226（`PAUSE_FOREVER` 常量、GameEvent 编解码、
`TryDispatchMsgSync` 调用方），把**暂停状态 API、`PauseForever` 外部调用方与重连缓存链**从索引推进到**源码级还原**：
修复/补全 67313 的状态与重连方法、还原 25143 重连/进房方法、还原 91761/33455/21920 的 `PauseForever` 调用方，并固化暂停原因枚举与调用计数事实。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）与基线 wxapkg 哈希；复用 Stage224 只读切片辅助函数。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–226 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；本报告中的语义说明为静态分析注记。

## 1. 还原方法与产物

- 切片：模块区间沿用 webpack 模块表正则；类方法用 `find_method_def(module, name, occurrence)`：匹配 `name(` → 配对括号 → 首个 `{` →
  `match_brace`；按（模块, 序号）定位，如 21920 的 `PauseServerMsg`/`ResumeServerMsg` 各出现静态与实例两次（`#0` 静态、`#1` 实例）。
  每个目标带 `expected_len`（字符数）校验，防锚点漂移。
- 校验：26 个 `.js` 切片逐一 `node --check` 通过（包入 `class __C {...}`）；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| dispatcher（67313 状态 API） | 13 | 1,663 | Reset / TryRecordMsgAfterReconnect / TryDispatchMsgSync / PauseForTime / Pause / ForceResume / IsPauseBy / IsPaused / HasPendingHoldableMsg / GetActivePauseReasonsStr / SetReconnectSvrMsgAction / ClearReconnectSvrMsgAction / OnLeaveRoom |
| reconnect（25143 重连/场景） | 6 | 6,461 | OnEnterRoomDirectEnd / OnGameSvrReconnectInfo / OnLeaveRoomEnd / OnMainsvrInfo / OnEnterRoomEnd / TryDealOrCacheLoginGameSvrRspInfo |
| pause_forever（外部调用方） | 7 | 1,954 | 91761 OnResult / 33455 DoPause+DoResume / 21920 PauseServerMsg+ResumeServerMsg（static+instance） |
| **合计** | **26** | **10,078** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage227_Source_Index.csv`） |

> 字节口径：`TryRecordMsgAfterReconnect` 含中文断言字符串 `"断线重回消息目前只可能因为有业务层Hold消息，所以才会延迟触发"`，
> 字符跨度 348，UTF-8 字节长度 404（`length` 列为字节数）。

切片清单（偏移为源 `ModuleInGameBase/game.js` 绝对字符偏移）：

| module | 方法 | 偏移 [start, end) | 字节 | 备注 |
|---|---|---|---:|---|
| 67313 | `Reset` | 544997–545248 | 251 | `Reset(o,l=!0,d=!1)` 清队列/清 leaving/可选清 hold 与白名单 |
| 67313 | `TryRecordMsgAfterReconnect` | 545598–545946 | 404 | `m_onSvrReconnectInfoAction!=null` 时非白名单事件入 `m_msgListAfterReconnect` |
| 67313 | `TryDispatchMsgSync` | 549306–549346 | 40 | `{this.DispatchMsg()}` |
| 67313 | `PauseForTime` | 551170–551221 | 51 | `PauseInner(o,l,d,!1)` |
| 67313 | `Pause` | 551221–551269 | 48 | `PauseInner(o,l,d,!0)`（默认 8e3 ms） |
| 67313 | `ForceResume` | 552501–552666 | 165 | 遍历 `m_holdDict` 回调参数 2，清空 |
| 67313 | `IsPauseBy` | 552666–552709 | 43 | `m_holdDict.has(o)` |
| 67313 | `IsPaused` | 552709–552750 | 41 | `m_holdDict.size>0` |
| 67313 | `HasPendingHoldableMsg` | 552750–552805 | 55 | `m_msgList.length>0` |
| 67313 | `GetActivePauseReasonsStr` | 552805–552961 | 156 | `${r[l]}(${l})`，空为 `"none"` |
| 67313 | `SetReconnectSvrMsgAction` | 552961–553125 | 164 | 断言 `IsPaused()`，写 action，清 `m_msgListAfterReconnect` |
| 67313 | `ClearReconnectSvrMsgAction` | 553125–553228 | 103 | action=null，清 `m_msgListAfterReconnect` |
| 67313 | `OnLeaveRoom` | 553228–553370 | 142 | `Reset("OnLeaveRoom",!1)` + `ClearReconnectSvrMsgAction()` + `m_isLeavingRoom=!0` |
| 25143 | `OnEnterRoomDirectEnd` | 653479–655145 | 1666 | 清 pending + `ClearReconnectSvrMsgAction()` → emit 25004 → 结果转 `TryDealOrCacheLoginGameSvrRspInfo` |
| 25143 | `OnGameSvrReconnectInfo` | 655145–655736 | 591 | 日志 `IsPaused`；清 pending/action；`EN3(Se)` → `TryDealOrCacheLoginGameSvrRspInfo` |
| 25143 | `OnLeaveRoomEnd` | 658742–659163 | 421 | 清 pending；`LogoutReason==9 && ResultID==0` → `OnGameSvrMsg(109087)` 否则事件 109087 |
| 25143 | `OnMainsvrInfo` | 657990–658742 | 752 | 触发一次 `m_pendingReconnectLoginAction`；InfoType==2 → `OnGameSvrMsg(109085/109405)` |
| 25143 | `OnEnterRoomEnd` | 659952–662549 | 2597 | `PauseForever(LoadModuleBySceneID)`…`finally Resume`；`Reset("OnEnterRoomEnd",!1)`；延迟重连登录直到 `OnMainsvrInfo` |
| 25143 | `TryDealOrCacheLoginGameSvrRspInfo` | 662708–663142 | 434 | `IsPaused()? IsCurGameStage()? SetReconnectSvrMsgAction(Se): Se()` |
| 91761 | `OnResult` | 1030859–1032103 | 1244 | `PauseForever(ShowResult=25)`，结算/结果动画定时链 |
| 33455 | `DoPause` | 1272890–1272988 | 98 | 静态方法；`!IsPauseBy(TranningGuide)` → `PauseForever(TranningGuide)` |
| 33455 | `DoResume` | 1272790–1272883 | 93 | `IsPauseBy(TranningGuide)` → `Resume(TranningGuide)` |
| 21920 | `PauseServerMsg`（static） | 4222725–4222866 | 141 | 静态；`Mn.m_msgPaused` 守卫；`PauseForever(TranningGuide)` |
| 21920 | `ResumeServerMsg`（static） | 4222873–4223009 | 136 | 静态；`m_msgPaused && IsPauseBy` → `Resume(TranningGuide)` |
| 21920 | `PauseServerMsg`（instance） | 4227656–4227801 | 145 | 实例；`this.m_msgPaused` 守卫；`PauseForever(TranningGuide)` |
| 21920 | `ResumeServerMsg`（instance） | 4227801–4227898 | 97 | 实例；`m_msgPaused` → `Resume(TranningGuide)` |

## 2. 分发器暂停状态 API（module 67313）

```js
Reset(o,l=!0,d=!1){ ... this.m_msgList.clear(),d||this.m_holdDict.clear(),this.m_isDispatching=!1,this.m_isLeavingRoom=!1,
  this.m_nonHoldMsgList.clear(),l||this.m_nonHoldMsgWhitelist.clear()}
TryRecordMsgAfterReconnect(o,l,d){ if(this.m_onSvrReconnectInfoAction==null)return!1; let c=this.m_nonHoldMsgWhitelist.get(o);
  return (c==null||!c)&&(C.u.assert(this.IsPaused(),"..."), this.m_msgListAfterReconnect.push({evtID:o,msg:l,errNo:d}), ..., !0) }
TryDispatchMsgSync(){this.DispatchMsg()}
PauseForTime(o,l,d=null){this.PauseInner(o,l,d,!1)}
Pause(o,l=8e3,d=null){this.PauseInner(o,l,d,!0)}
ForceResume(o){ for(let[d,c]of this.m_holdDict) c.Item2?.call(c,2); this.m_holdDict.clear() }
IsPauseBy(o){return this.m_holdDict.has(o)}   IsPaused(){return this.m_holdDict.size>0}
HasPendingHoldableMsg(){return this.m_msgList.length>0}
GetActivePauseReasonsStr(){ ... o.push(`${r[l]}(${l})`) ... }
SetReconnectSvrMsgAction(o){ ..., C.u.assert(this.IsPaused()), this.m_onSvrReconnectInfoAction=o, this.m_msgListAfterReconnect.clear() }
ClearReconnectSvrMsgAction(){this.m_onSvrReconnectInfoAction=null,this.m_msgListAfterReconnect.clear()}
OnLeaveRoom(){this.DispatchTrialBeanMoneyBeforeLeave(),this.Reset("OnLeaveRoom",!1),this.ClearReconnectSvrMsgAction(),this.m_isLeavingRoom=!0}
```

- 与 Stage225 的 `PauseInner` / `Resume` / `ResumeInner` / `PauseForever` 组合：`PauseForTime`/`Pause` 只是 `PauseInner` 包装；
  `ResumeInner` 的回调参数 `l` 为 0（显式 Resume）、1（超时）或 2（`ForceResume`）。
- **暂停原因枚举**（module 67313 头部 `(n=r||(r={}))[...]`，导出别名 `n`）：共 **379 项（0..378）**。关键值：
  `TranningGuide=13`、`NewbieGuideJJP=12`、`ShowResult=25`、`FinaResult=53`、`GuideJL=137`、`LoadGameRes=144`、`PlayMatchVS=149`、`LoadModuleBySceneID=280`。
  `PauseForever` 的断言只允许 8 个原因：`ShowResult(25)、FinaResult(53)、NewbieGuideJJP(12)、TranningGuide(13)、GuideJL(137)、LoadGameRes(144)、LoadModuleBySceneID(280)、PlayMatchVS(149)`。
- **`m_isLeavingRoom` 生命周期**：构造 `=!1` → `OnLeaveRoom` 置 `!0` → `OnGameSvrMsgInternal` 对非 109087 事件直接 return（Stage225 原文）→ `Reset` 复位 `!1`。
- **`m_holdDict` 计数语义**：`IsPaused()` 为 `size>0`；`HasPendingHoldableMsg()` 仅看 `m_msgList`（非 hold 队列不在内）。

## 3. PauseForever 外部调用方（6 处 / 5 模块）与恢复配对

| 调用模块 | 方法（本阶段切片） | 原因 | 恢复配对 |
|---|---|---|---|
| 25143 | `OnEnterRoomEnd` | `LoadModuleBySceneID=280` | 同方法 `finally{Oe.c.Instance.Resume(Oe.n.LoadModuleBySceneID)}`；`loadModuleByPlayMode` 20s 超时后仍走 finally；成功后再 `Reset("OnEnterRoomEnd",!1)` |
| 91761 | `OnResult` | `ShowResult=25` | Stage226 的 4 个 `Resume(ShowResult)` 调用方（95795/4700 `AutoStartGame`、10656/86944 `dispose`） |
| 7639 | `bindDependencyEvent`（Stage224 已还原，未重复切片） | `LoadGameRes=144` | 同方法加载完成回调 `Resume(LoadGameRes)` |
| 33455 | `DoPause` | `TranningGuide=13` | `DoResume`（`IsPauseBy` 守卫后 `Resume`） |
| 21920 | `PauseServerMsg`（static） | `TranningGuide=13` | `ResumeServerMsg`（static，`Mn.m_msgPaused && IsPauseBy` → `Resume`） |
| 21920 | `PauseServerMsg`（instance） | `TranningGuide=13` | `ResumeServerMsg`（instance，`this.m_msgPaused` → `Resume`） |

- 计数（别名解析 `.c.Instance.<name>(`，core 排除 67313）：`PauseForever=6`（外部）、`Pause=17`、`PauseForTime=4`、`ForceResume=3`、`Resume=28`、
  `IsPauseBy=9`、`IsPaused=5`、`HasPendingHoldableMsg=1`（唯一调用方 70327 `OnGiveCardTimeupCommon`，其 `&& HasPendingHoldableMsg() && IsFightMode...` 语义未在 Stage227 展开）。
- `ForceResume` 调用方（3）：69641 `SendGameSoMsg`、16155 `LeaveRoomForChangeScene`、84129 `UILeaveRoomHoldService`（本阶段仅计数，未切片）。
- **未切片**：别名解析的全部状态通道调用方共 49 个唯一包含方法（约 27.7KB，含 `Pause`/`PauseForTime`/`PauseForever`/`Resume`/`IsPauseBy`/`ForceResume`/`HasPendingHoldableMsg`；
  其中 6 个文件已在 Stage224/226 还原：7639 `bindDependencyEvent`、82924 `RequestStartGame`、95795/4700 `AutoStartGame`、10656/86944 `dispose`），
  剩余 43 个方法（约 24.2KB）列为 Stage228 候选。

## 4. 重连缓存链（25143 + 67313）

静态链（A）：

1. **发起/缓存判定**：`25143 OnGameSvrReconnectInfo(z,Se)` → 日志 `GameSvrMsgDispatcher.IsPaused=...` → `m_pendingReconnectLoginAction=null` →
   `ClearReconnectSvrMsgAction()` → `Ye=(0,Ge.EN3)(Se)` → `z==0&&Ye!=null` 时 `TryDealOrCacheLoginGameSvrRspInfo(Ye)`。
2. **缓存或直行**：`TryDealOrCacheLoginGameSvrRspInfo(z)` 构造 `Se=()=>{...OnEnterRoomEnd(...)}`：
   `Oe.c.Instance.IsPaused() ? (IsCurGameStage() ? SetReconnectSvrMsgAction(Se) : (log, Se())) : Se()`。
3. **设置缓存 action**：`SetReconnectSvrMsgAction(o)` 断言 `IsPaused()` → `m_onSvrReconnectInfoAction=o` → 清 `m_msgListAfterReconnect`。
4. **重连期间入队**：`OnGameSvrMsgInternal` 顶部 `TryRecordMsgAfterReconnect(o,l,d) || ...`（Stage225 原文）：当 `m_onSvrReconnectInfoAction!=null`
   且事件不在 `m_nonHoldMsgWhitelist` → 断言 `IsPaused()` → `m_msgListAfterReconnect.push({evtID,msg,errNo})`，返回 true（不进入普通队列）。
5. **派发与回放**：`DispatchMsg`（Stage225 原文）在 `!IsPaused()` 且 `m_onSvrReconnectInfoAction!=null` 时：取出 action → 置空 → `try{action()}catch(CrashSight)` →
   断言 action 仍为 null → 逐条 `OnGameSvrMsgInternal(l.evtID,l.msg,l.errNo)` 回放 `m_msgListAfterReconnect` → `clear()` → 再派发 `m_msgList`。
   `action()` 即 `OnEnterRoomEnd` 匿名回调 → 若重连中（`Ot`）且 `IsCurPlayingStage()`，将 `m_pendingReconnectLoginAction=()=>{qe(),gt()}` 并 `RequestMainsvrInfo()` 后返回；
   待 `OnMainsvrInfo` 首次调用时触发该 pending（取出置空后 `Be()`），随后按 InfoType==2 发 `OnGameSvrMsg(109085)` / `109405`。
6. **清理路径**：
   - `25143 OnGameSvrReconnectInfo`：`m_pendingReconnectLoginAction=null` + `ClearReconnectSvrMsgAction()`；
   - `25143 OnEnterRoomDirectEnd`：同上 + `emit(25004,z)`，结果转 `TryDealOrCacheLoginGameSvrRspInfo(Ye)`；
   - `25143 OnLeaveRoomEnd`：`m_pendingReconnectLoginAction=null`；`LogoutReason==9 && ResultID==0` 走 `OnGameSvrMsg(109087)`，否则 `emit(109087,Ye)`；
   - `67313 OnLeaveRoom`：`Reset("OnLeaveRoom",!1)`（清 `m_isLeavingRoom=false` 后置 `true`）+ `ClearReconnectSvrMsgAction()` + `m_isLeavingRoom=!0`；
   - 外部调用方 `OnLeaveRoom()` 仅 mod43213 一处。
7. **事实计数**：`m_pendingReconnectLoginAction` 9 处（全在 25143：ctor/OnEnterRoomByQuickEnd/OnEnterRoomDirectEnd/OnGameSvrReconnectInfo/OnLeaveRoomEnd/OnEnterRoomEnd/OnMainsvrInfo×3）；
   `SetReconnectSvrMsgAction(` 2（定义 + 1 调用）；`ClearReconnectSvrMsgAction(` 4（定义 + OnLeaveRoom + 25143×2）；`TryRecordMsgAfterReconnect(` 2（定义 + OnGameSvrMsgInternal 调用）。

## 5. `IsPauseMsgCrossStageGameResult` 置位检查

- core 全量（47 包扫描仅 1 个文件命中）共 **7 处**：module 20939（12,389B 配置模块）三处预设默认 `=!1`（绝对偏移 1248001 / 1252708 / 1254924，
  分别位于三个配置构造函数内：`ce.IsPauseMsgCrossStageGameResult=!1`、`ce.IsPauseMsgCrossStageGameResult=!1`、`Ie.IsPauseMsgCrossStageGameResult=!1`）；
  其余 4 处为检查点：95795 `AutoStartGame`、4700 `AutoStartGame`、10656 `dispose`、86944 `dispose`（Stage226 已还原检查分支）。
- **结论（A→D 边界）**：静态源码中不存在 `IsPauseMsgCrossStageGameResult=!0`；若运行时不经过配置改写/热更/原生注入，该标志恒为 false，
  TrainAutoStart/dispose 走的始终是“立即恢复 ShowResult + TryDispatchMsgSync”分支；置位来源未确定（D）。

## 6. 分发器状态事实（`Stage227_Dispatcher_State_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | PauseReason enum (67313 r/n) | 379 | module 67313 头部 `(n=r||(r={}))[...]`：379 项 0..378；ShowResult=25, LoadGameRes=144, TranningGuide=13, LoadModuleBySceneID=280 |
| F-02 | PauseForever allowed reasons | 8 | 断言列表：ShowResult(25)、FinaResult(53)、NewbieGuideJJP(12)、TranningGuide(13)、GuideJL(137)、LoadGameRes(144)、LoadModuleBySceneID(280)、PlayMatchVS(149) |
| F-03 | `PauseForever(` call sites | total=7, external=6 | 67313 定义 + mod25143×1 / mod91761×1 / mod7639×1 / mod33455×1 / mod21920×2 |
| F-04 | Pause / PauseForTime / ForceResume calls | Pause=17, PauseForTime=4, ForceResume=3 | 别名解析；ForceResume 调用方 mod69641 / mod16155 / mod84129 |
| F-05 | `Resume(` calls | 28 | 别名解析（23 个模块，含 Stage224/225/226 已还原站点） |
| F-06 | IsPauseBy / IsPaused / HasPendingHoldableMsg calls | IsPauseBy=9, IsPaused=5, HasPendingHoldableMsg=1 | 别名解析；HasPendingHoldableMsg 仅 mod70327 |
| F-07 | `SetReconnectSvrMsgAction(` | 2 | 67313 定义 + 25143 `TryDealOrCacheLoginGameSvrRspInfo` |
| F-08 | `ClearReconnectSvrMsgAction(` | 4 | 67313 定义 + OnLeaveRoom + 25143 OnEnterRoomDirectEnd + OnGameSvrReconnectInfo |
| F-09 | `TryRecordMsgAfterReconnect(` | 2 | 67313 定义 + OnGameSvrMsgInternal 顶部调用 |
| F-10 | `m_isLeavingRoom` | 4 | 构造 false；Reset false；OnGameSvrMsgInternal 守卫；OnLeaveRoom true |
| F-11 | `OnLeaveRoom(` | 2 | 67313 定义 + 外部 mod43213 调用 |
| F-12 | `IsPauseMsgCrossStageGameResult` | 7 | 20939 三处默认 `=!1` + 4 个检查点；无 `=!0` 赋值 |
| F-13 | `m_pendingReconnectLoginAction` | 9 | 仅 25143；OnMainsvrInfo 触发一次；OnEnterRoomEnd 延迟设置 |

## 7. 证据等级

- **A 静态源码（本阶段新增）**：26 方法切片（10,078B）偏移精确、`node --check` 通过；67313 状态/重连方法、25143 重连/进房方法、
  91761/33455/21920 `PauseForever` 调用方均为原文切片；`DispatchMsg`/`OnGameSvrMsgInternal` 原文见 Stage225 `module_67313`。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；重连回放、`ForceResume`、暂停/恢复真实时序均未运行观测。
- **C 交叉印证**：`PauseForever` 6 处外部调用与 8 个允许原因、`Resume` 配对自洽；`Set/Clear/TryRecord` 与 `DispatchMsg` 回放段一致；`IsPauseMsgCrossStageGameResult`
  默认 false 且 Stage226 恢复调用方位于“非跨阶段暂停”分支。
- **D 未确定**：`IsPauseMsgCrossStageGameResult=!0` 的可能来源；重连链在真实断线/重连下的消息顺序；玩法层动画 `Pause`/`Resume` 调用方的业务语义（Stage228）；
  `m_msgListAfterReconnect` 回放时 `TryRecordMsgAfterReconnect` 二次命中的边界（此时 action 已置空，返回 false 进入普通队列，静态上自洽但未运行验证）。

## 8. 自测结果

`tools/test_stage227_tools.py` → `Stage227_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：26 个切片逐一与源 `[start:end)`、字节长度、SHA-256 相等。
4. `restored_js_syntax_valid`：26 个 `.js` 切片 `node --check` 全部通过。
5. `dispatcher_state_api_restored`：13 个 67313 切片包含关键原文（Reset 清空/复位、TryRecord 断言与入队、Pause/PauseForTime 包装、ForceResume 回调参数 2、IsPause*、Set/Clear、OnLeaveRoom）。
6. `reconnect_chain_restored`：6 个 25143 切片包含 Clear/Set/TryDeal/pending 触发与 `OnEnterRoomEnd` 的 `PauseForever`+`finally Resume`+延迟 pending。
7. `pause_forever_callers_restored`：91761 `OnResult` 前缀与 33455/21920 六个方法的全等文本断言。
8. `pause_resume_chain_csv_consistent`：17 行 C-01..C-17；引用文件存在；4 个原因值文本存在。
9. `dispatcher_state_facts_counted`：F-01..F-13 与 core 实测一致；`alias_calls` 重算 17/4/3/28/9/5/1/6 一致。
10. `previous_stage_sentinels_unchanged`：Stage222 P3、Stage223、Stage224、Stage225、Stage226 报告/索引哈希不变。

## 9. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage226 | Stage227 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 95% | 14.25% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 60% | 63% | 12.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 28% | 32% | 6.40% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 63.85% | — | **65.25%** |

- 说明：Stage227 把 C 提高 3 个百分点（暂停/重连状态链与原因枚举计数），D 提高 4 个百分点（暂停/恢复配对语义与重连回放机制）；
  数值为工程范围加权估算，非字节级源码恢复率或最终交付率。

## 10. 未完成事项与下一阶段建议

1. **其余玩法层 Pause/PauseForTime/Resume 调用方（Stage228 候选）**：全部状态通道调用方 49 个唯一包含方法 / 约 27.7KB，扣除已还原的 6 个（7639/82924/95795/4700/10656/86944）后
   剩余 43 个方法 / 约 24.2KB，覆盖出牌/发牌/结算/多倍/场景加载/引导等动画暂停原因（如 `GiveCardAnim=30`、`DealCardAnim=20`、`MultiUpEnd=22`、`OrderResult=24` 等）。
2. **`ForceResume` 调用方**：69641 `SendGameSoMsg`、16155 `LeaveRoomForChangeScene`、84129 `UILeaveRoomHoldService`（3 处未切片）。
3. **`OnLeaveRoom` 外部调用方**：mod43213（1 处未切片）；`OnEnterRoomByQuickEnd`（清 pending 的 2,285B 方法未切片）。
4. **运行时端到端验证（需新授权）**：重连回放、`PauseForever(LoadModuleBySceneID)` 时序、`IsPauseMsgCrossStageGameResult` 真实值。
5. **其余未决**：Stage226 的 `OtherInfo.Value` module 65333；`OnRoomNotify` 其它 case；Stage223 的 183 无监听事件清单。
6. **归档**：本阶段产物按 Stage220–226 结构上传 GitHub（`recovery_stages/stage227/` + `analysis/stage227/` 镜像）。

## 11. 交付文件清单（scratch/stage227_kit/）

- `README.md`、`inputs/Stage227_Input_Sources.json`
- `tools/stage227_restore.py`、`tools/test_stage227_tools.py`
- `analysis/stage227/Stage227_Progress_Report.md`（本文件）
- `analysis/stage227/Stage227_Source_Index.csv`（26 行）
- `analysis/stage227/Stage227_Pause_Resume_Chain.csv`（17 行）
- `analysis/stage227/Stage227_Dispatcher_State_Facts.csv`（13 行）
- `analysis/stage227/Stage227_Machine_Summary.json`
- `analysis/stage227/Stage227_Test_Results.json`
- `restored/methods/dispatcher/`（13 个 `.method.js`）
- `restored/methods/reconnect/`（6 个 `.method.js`）
- `restored/methods/pause_forever/`（7 个 `.method.js`）
