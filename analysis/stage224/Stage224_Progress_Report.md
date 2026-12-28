# Stage224 阶段报告：AsyncLoad 关联源码还原（109076 监听器 / CardWidgetResLoadTasks / Newbie 3713 / SetLoadDefs 调用方静态追踪）

## 0. 阶段范围与约束

**目标**：承接 Stage222（P3 真实采集 1 条 `SetLoadDefs` 记录）与 Stage223（3713/109076 动态事件语义与消费者深度还原），
把消费者链路从“索引/行表”推进到**源码级还原**：按原始字节偏移精确切出相关 webpack 模块、16 个 `109076` 监听器方法、
3713 门控回调、`CardWidgetResLoadTasks` 实现与依赖方法、Newbie `g.w.U(3713)` 发射点，并对 `SetLoadDefs` 调用方做全树静态追踪。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、`scratch/wasmcode.wasm` 与基线 wxapkg 哈希。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**。
- 未改动 Stage220/Stage221/Stage222 原始资料与 fixtures，未改动 Stage223 交付物；旧阶段哨兵文件哈希在自测中校验通过。
- 还原文件是**未美化的原始 minified JS 精确切片**（起始/结束偏移与 SHA-256 均记录在 `Stage224_Source_Index.csv`），
  不是原作者的 TypeScript/C# 工程源码；本报告中的语义说明均为分析注记，与原始切片严格区分。

## 1. 还原方法与可复现性

- 输入哈希固定：核心包 JS `1696afbb…783758`、wxapkg `49ee3223…9477b3`、Newbie JS `85664681…10edce`、
  ModuleBase JS `ce2875c6…ed675b`、Framework JS `6e4636e1…0fa115`、ModuleOutGame JS `9f43476f…2eff55`、
  `wasmcode.wasm` `bd3d80e8…8c8a17`。
- 模块定位：通用 webpack 模块表正则 `(\d+):function\([^)]*\)\{` 建立 `(module_id, start, end)` 区间；
  模块切片为 `[start, end)`（end 为下一模块起点，末尾含分隔逗号）。
- 方法定位：在目标模块区间内匹配 `name(args){`，用自研 JS 括号扫描器（处理字符串 / 模板字面量 `${}` / 注释 / 正则字面量）
  找到配对 `}`，切片为 `[签名起点, 配对右括号]`。
- 16 个 `109076` 监听器：按 `this.onEvent(109076, this.<Handler>)` 出现顺序逐一配对同模块内最近的“向前定义”的方法体；
  对 module 21920 中的一个模块三个监听器（两个同名 `OnEventTSDKStartGame`、一个 `OnEventStartGame`）经上下文核对：
  - 注册偏移 4260615（`ViewCtrlGameStartAnim.bindAllEvents`）→ `OnEventTSDKStartGame` 定义 4260865（705B）；
  - 注册偏移 4270257（`ViewCtrlInGameRuleTipsBtn.bindAllEvents`）→ `OnEventStartGame` 定义 4270429（32B）；
  - 注册偏移 4291054（`ViewCtrlPlayerInfoPieceChairCtrl.bindAllEvents`）→ `OnEventTSDKStartGame` 定义 4291101（49B）。
- 语法校验：每个还原 `.js` 切片经 `node --check` 包装校验（module 切片放入 `const __M = { … };`，method/listener 切片放入 `class __C { … }`），31/31 通过；`g.w.U(3713)` 上下文摘录为 `.txt` 不参与 JS 校验。

## 2. 还原产物统计

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| 模块（module） | 10 | 21,570 | 核心 4 个 + ModuleBase 3 个 + Framework 1 个 + ModuleOutGame 2 个 |
| 方法（method） | 5 | 2,013 | 门控 2 个（7639）+ 入口/任务 2 个（144）+ Newbie `TTc` 1 个 |
| 监听器（listener） | 16 | 1,593 | 全部 109076 静态监听器方法体 |
| 上下文摘录（excerpt） | 1 | 220 | Newbie `g.w.U(3713)` 发射点上下文 |
| **合计** | **32** | **25,396** | 全部带起始/结束偏移与 SHA-256 |

模块清单（完整 SHA-256 见 `Stage224_Source_Index.csv`）：

| module | 包 | 符号 | 偏移 [start, end) | 长度 | sha256 前 16 位 |
|---|---|---|---|---|---:|---|
| 144 | `_-1565087784_482` | InGameAsyncLoadUIManager | 1213529–1219707 | 6178 | `fd36066b1a48…` |
| 7639 | `_-1565087784_482` | AsyncLoadEventHook | 1184516–1186089 | 1573 | `acc89cedac86…` |
| 86939 | `_-1565087784_482` | AsyncLoadMgr | 1257894–1260284 | 2390 | `5ba324f506df…` |
| 11670 | `_-1565087784_482` | CardWidgetResLoadTasks | 1223048–1223280 | 232 | `10ceeb2d838d…` |
| 60205 | `_-2103025393_482` | ResourceDefHelpers | 542801–543188 | 387 | `156d45d37e8d…` |
| 25209 | `_-2103025393_482` | StageEntriesCfg | 551699–552713 | 1014 | `5580ca7e290f…` |
| 90494 | `_-2103025393_482` | StageBase | 550021–551699 | 1700 | `91290f3db622…` |
| 52133 | `_-1246739020_482` | EventBusBase | 157935–158524 | 589 | `83ebd482a89e…` |
| 91779 | `_1212887198_482` | CardResLoader | 572766–577500 | 4766 | `814f602616c2…` |
| 43751 | `_1212887198_482` | DDZPool | 451146–453887 | 2741 | `4d8c95bdf321…` |

> 说明：本阶段模块切片长度为 `end - start`（end 为下一模块起点，含末尾分隔符），比 Stage222 静态证据中
> “`min(later) - 2`”口径多 2 个字节；两者为同一模块文本，仅边界约定不同。

## 3. 109076 监听器源码还原（16 个，14 模块）

全部监听器位于 `_-1565087784_482` `/src/Unity/ModuleInGameBase/game.js`；精确源码见 `restored/listeners/`。
“参数引用”列由脚本静态检查：方法体内**没有任何**对形参标识符的引用 → 静态确认 16 个监听器全部忽略 payload（GameEvent）。

| # | module | kind | 角色（Stage223 标注） | handler | 定义区间 | 长度 | 参数引用 | 源码（短方法全文；长方法给开头） |
|---:|---:|---|---|---|---|---:|---|---|
| 1 | 26476 | service | share-card controller (class l, adapter user) | OnEventTSDKStartGame | 249744–249812 | 68 | 无 | `OnEventTSDKStartGame(c){this.IsShareStart&&this.RequestShareCard(5)}` |
| 2 | 75176 | service | LuckyGuard items controller (class f) | OnEventResetLuckyGuardTimes | 329612–329688 | 76 | 无 | `OnEventResetLuckyGuardTimes(h){D.i.Instance.ResetLuckyGuardHasBoughtTimes()}` |
| 3 | 6159 | service | in-game broadcast/game-start controller (class o) | OnEventTSDKStartGame | 683662–683713 | 51 | 无 | `OnEventTSDKStartGame(d){this.TryTriggerBroadcast()}` |
| 4 | 39617 | service | presence/session state controller (class D) | OnEventTSDKStartGame | 718000–718053 | 53 | 无 | `OnEventTSDKStartGame(){C.s.Instance.setStateAsBusy()}` |
| 5 | 48755 | controller | in-game root/UI controller (class Ye) | OnEventStartMatching | 1012161–1012199 | 38 | 无 | `OnEventStartMatching(){this.resetUI()}` |
| 6 | 95795 | controller | in-game root UI controller (class Lt) | OnEventTSDKStartGame | 1197735–1197838 | 103 | 无 | `OnEventTSDKStartGame(A){m.e.ViewChairAuto(_=>{…this.m_vcReadyImgs.ShowImg(_,!1)})}` |
| 7 | 33464 | view | ViewCtrlCardLeftRoot | OnEventStartMatching | 1496365–1496403 | 38 | 无 | `OnEventStartMatching(){this.HideAll()}` |
| 8 | 7767 | view | ViewCtrlPlayingTopMidBase | OnEventGameStart | 1619625–1619739 | 114 | 无 | `OnEventGameStart(m){C.V.Instance.IsCurPlayingStage()&&y.h.getInstance().SceneBaseInfoIsReady()&&this.ShowTopMid()}` |
| 9 | 22534 | view | ViewCtrlCardContainer / ViewCtrlSelfHandCard | OnEventStartMatching | 1665871–1665923 | 52 | 无 | `OnEventStartMatching(){this.m_cardContainer.Clear()}` |
| 10 | 96083 | view | ViewCtrlSelfPreGiveCard | OnEventStartMatching | 1671177–1671265 | 88 | 无 | `OnEventStartMatching(){this.ClearPreGiveCardClick(),this.m_preGiveCardContainer.Clear()}` |
| 11 | 24563 | view | ViewCtrlSocialTeamFriendInvite | OnEventTSDKStartGame | 1715256–1715294 | 38 | 无 | `OnEventTSDKStartGame(v){this.Show(!1)}` |
| 12 | 74518 | view | ViewCtrlSocialTeamPlayerInfoInGame | OnEventTSDKStartGame | 1727203–1727241 | 38 | 无 | `OnEventTSDKStartGame(g){this.Show(!1)}` |
| 13 | 11683 | view | ViewCtrlSocialTeamPopChangeSeatInGame | OnEventTSDKStartGame | 1729486–1729536 | 50 | 无 | `OnEventTSDKStartGame(){this.CancelTimerAndClose()}` |
| 14 | 21920 | view | ViewCtrlGameStartAnim | OnEventTSDKStartGame | 4260865–4261570 | 705 | 无 | `OnEventTSDKStartGame(R){this.m_objGameStart.SetActive(!0);let P=S.F.GetPlayModeBySceneID(d.n.SceneID);…}`（含 Gxfc 实时语音开关判断、玩家信息刷新等，见还原文件） |
| 15 | 21920 | view | ViewCtrlInGameRuleTipsBtn | OnEventStartGame | 4270429–4270461 | 32 | 无 | `OnEventStartGame(){this.start()}` |
| 16 | 21920 | view | ViewCtrlPlayerInfoPieceChairCtrl | OnEventTSDKStartGame | 4291101–4291150 | 49 | 无 | `OnEventTSDKStartGame(R){this.RefreshPlayerInfo()}` |

**结论（静态）**：与 Stage223 行为分类一致 —— 109076 的 16 个监听器均为 `OnEventTSDKStartGame` / `OnEventStartMatching` /
`OnEventGameStart` / `OnEventResetLuckyGuardTimes` 的 UI/服务复位、隐藏、刷新动作，**均不读取事件参数**；
Stage223 中“监听器是否实际执行、为何保留 GameEvent payload”仍需运行时证据（证据 D，未变）。

## 4. 3713 消费者与 Newbie 全局总线

### 4.1 核心包（网络 3713 → 动态 331049 → 门控）

- 核心包 566 个模块中 `onEvent(3713…` 出现 **0 次**（无字面量业务监听器）；`3713` 字面量仅在 module 31633（PurePB schema，4 处，偏移 3611432/3620980/3629396/3629504）。
- 唯一消费者是 AsyncLoad 动态生成的 `331049`：`restored/methods/event_bus/module7639_addSplitMsgs.method.js` 分配 `n=++m_useEvtID` 并 `G.c.Instance.AddSplitMsg(r,[n,r])`；
  `restored/methods/event_bus/module7639_bindDependencyEvent.method.js` 注册 `onEvent(entry.EvtID, cb)`，回调取 `D._.GetAsyncLoadMgr()`，过滤 `IsResLoadFinish` 未完成资源，
  非空则 `PauseForever(g.n.LoadGameRes=144)`，逐个 `WaitForLoadComplete(def, cb)`，全部完成后 `Resume(144)`。
- `restored/methods/module144/SetLoadDefs.method.js` 为入口方法完整切片（730B），`restored/methods/module144/LoadTask.method.js` 为任务定义调度：
  `LoadTask(d,c){…this.m_loadedSet.has(d.taskName)?c():d.loadTask(()=>{c()})}`。

### 4.2 Newbie 包（独立 txHappy 全局总线，非网络 3713）

- `_-1117166294_482/src/NewbieAndBackflow/game.js` 中 `g.w.U(3713)` 仅 1 次，位于匿名类 `x6=class extends g.ki{…}` 的 `TTc()` 方法（偏移 95671–95814，163B，精确切片 `restored/methods/newbie/CtrlNewbieAndBackflow_TTc.method.js`）：

```js
TTc(){return(this.$W?Y6f(this):X6f(this))?!1:(g.Jk("活动已下线",()=>{g.M.m.info("CtrlNewbieAndBackflow isActivityOffline 活动已下线")}),
g.w.U(3713),!0)}
```

- 语义：`CtrlNewbieAndBackflow` 判断活动是否下线，**下线时**在 `g.w`（`GameGlobal.txHappy.w`）全局总线 `U(3713)` 发射；Newbie 包内 `.on(3713,` 0 次。
- 与核心包网络 3713 为**同名不同总线**：Stage223 已确认不得合并；本阶段还原了发射点源码，但监听方/业务效果仍无静态或运行时命中证据（D）。

## 5. CardWidgetResLoadTasks 源码闭包

- 定义：`restored/modules/module_11670_CardWidgetResLoadTasks.module.js`（232B，偏移 1223048–1223280）：

```js
11670:function(rn,be,t){t.d(be,{b:()=>y});var e=t(43751),C=t(91779);let y={taskName:"CardWidgetResLoadTasks",loadTask:G=>ia(null,null,function*(){let D=C.q.Instance.Init(),b=e.t.Instance.AsyncInit();yield D,yield b,G==null||G()})}}
```

- 依赖还原：
  - `t(91779)` → `restored/modules/module_91779_CardResLoader.module.js`（ModuleOutGame，4766B）。`Init()`：`l.RegisterAdapter()`、`await S.n.DownloadLatestItemRes(m.$.DEFAULT_CARD_SKIN_ID)`，随后 `LoadCardSkin(DEFAULT_CARD_SKIN_ID)`。
  - `t(43751)` → `restored/modules/module_43751_DDZPool.module.js`（ModuleOutGame，2741B）。`AsyncInit()`：`IsPoolInited` 检查 / `m_initTask` 复用 / 创建 `CS.PathologicalGames.PoolManager.Pools.Create…` 对象池。
- 调度与完成判定：
  - module 144 `LoadTask(d,c)` 调用 `d.loadTask(cb)`，回调 c() 标记完成（`m_loadedSet` 由 `PushFinishTask` 维护）。
  - `IsResLoadFinish(def)` 对 task 定义判定 `this.m_loadedSet.has(d.taskName)`；`SetLoadDefs` 为 34 个资源（含本 task）建立 `dependentOnEvents= [109076,3713]` 与 split map 331048/331049，事件到达后由门控回调等待上述两个依赖异步初始化完成。
- 仍然未知（D）：`LoadCardSkin`/`Pools.Create` 内部资源细节、运行时完成顺序与是否实际暂停/恢复（需运行时）。

## 6. SetLoadDefs 调用方静态追踪（未定位，证据 D）

`Stage224_SetLoadDefs_Caller_Trace.csv` 逐项记录（全部为只读静态统计）：

| # | 探针 | 范围 | 命中 | 说明 |
|---:|---|---|---:|---|
| 1 | 字面量 `SetLoadDefs` | 全部 49 个抽取 JS 文件（47 包副本） | 1 | 仅核心包 module 144 定义本身（偏移 1215781） |
| 2 | 字面量调用点（排除定义） | 全部抽取 JS | 0 | 无 `.SetLoadDefs(` / `["SetLoadDefs"]` 等 |
| 3 | `SetLoadDefs` / `InGameAsyncLoadUIManager` | `wasmcode.wasm`（11,148,689B） | 0 | 原生 wasm 内亦无明文字符串 |
| 4 | `t(144)` 引用 | 核心包 | 2 | module 86939：`m=t(144)` 且 `this.m_asyncLoadMgr=new m.h`；module 21920：裸副作用 require |
| 5 | 字面量 `InGameAsyncLoadUIManager` | 核心包 | 13 | 全部位于 module 144 自身（类声明/日志文案） |
| 6 | 属性 `m_asyncLoadMgr` | 核心包 | 7 | 全部位于 module 86939（创建/Set/Get/dispose） |
| 7 | 属性 `AsyncLoadDefs` | ModuleBase | 3 | module 25209 setter/getter + module 91958 读取（GetStageEntriesByNameAfterAllModuleLoaded 路径） |
| 8 | 结论 | 静态 | — | JS/wasm 无字面量调用点；唯一 JS 实例在 module 86939 构造时创建；调用方必须是非字面量路径（原生/puerts 桥或动态派发），保持未定位 |

**与运行时观测的关系**：Stage222 P3 真实采集证明进入斗仙牌房间时 `SetLoadDefs` 被调用 1 次（`async_load_mode=true`，`T=[109076,3713]`，34 资源），
但未捕获调用栈；本阶段排除了“JS 明文调用”可能，下一步需要在获得授权后做调用栈观测（或继续在原生/C#/数据驱动侧追踪）。

## 7. 证据等级总结

- **A 静态源码（本阶段新增）**：10 个模块完整切片、5 个方法切片、16 个监听器方法体、Newbie `TTc()` 发射点，全部偏移精确、SHA-256 可复核、`node --check` 通过。
- **B 运行时证据**：仍仅来自 Stage222 P3 的 1 条 `SetLoadDefs` 注册记录（未新增采集）。
- **C 交叉印证**：本阶段还原的 module 11670/91779/43751 闭包与 P3 采集的 34 资源中 task `CardWidgetResLoadTasks` 名称一致；module 7639 门控方法与 Stage223 关系表一致。
- **D 未确定**：`SetLoadDefs` 调用方（非 JS 字面量）、3713 网络业务语义与 payload、Newbie `g.w.U(3713)` 监听方、109076 实际派发/暂停恢复、`LoadCardSkin`/`Pools` 内部细节。

## 8. 自测结果

`tools/test_stage224_tools.py`（输出 `Stage224_Test_Results.json`）：**9/9 通过**。

1. `input_hashes_match_baseline`：核心 JS / wxapkg / wasm / Newbie JS 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 内产物一致。
3. `restored_slices_match_source_offsets`：32 个还原文件逐一与源文件 `[start:end)` 及 SHA-256 相等。
4. `restored_js_syntax_valid`：31 个 `.js` 切片包装后 `node --check` 全部通过。
5. `listeners_109076_count_structure_and_payload_unused`：16 个监听器、4/2/10 分布、14 模块；注册表达式与定义切片精确；形参在方法体内均未被引用。
6. `card_widget_res_load_tasks_closure`：module 11670 文本、91779 `Init()`、43751 `AsyncInit()`、module 144 `LoadTask` 校验通过。
7. `newbie_3713_emit_and_gate_restored`：`TTc()` 含 `g.w.U(3713)` 且 Newbie 仅 1 次；核心包 `onEvent(3713` 0 次；门控方法含 `GetAsyncLoadMgr/IsResLoadFinish/PauseForever`。
8. `setloaddefs_caller_trace_invariants`：字面量 1、调用点 0、wasm 0、`t(144)` 模块 `[21920, 86939]`、结论为 non-literal。
9. `previous_stage_sentinels_unchanged`：Stage222 P3 真实采集与 Stage223 报告哈希不变，源抽取 JS 哈希不变。

## 9. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage223 完成度 | Stage224 完成度 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 95% | 14.25% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 85% | 90% | 18.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 45% | 50% | 10.00% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 25% | 25% | 5.00% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 58.25% | — | **60.25%** |

- 说明：Stage224 只把 B（源码级门控/任务闭包还原）与 C（16 监听器方法体 + 3713 发射点源码）各提高约 5 个百分点，其余不变；
  该数值是工程范围加权估算，不是字节级源码恢复率、运行时等价率或最终交付率。E 类运行时端到端证据未变。

## 10. 未完成事项与下一阶段建议

1. **SetLoadDefs 调用方**：JS/wasm 无字面量调用点；需（获授权后）运行时调用栈观测，或在原生/C#/数据配置侧继续追踪；当前仅能确认唯一 JS 实例位于 module 86939 的 `m_asyncLoadMgr`。
2. **3713 网络语义与 payload**：仍无真实 payload 样本；Newbie 总线 3713 与网络 3713 的区分已由源码确认（不同总线）。
3. **运行时端到端验证（最高优先，需新授权）**：捕获 3713/109076 实际派发、16 监听器执行、`PauseForever(144)/Resume(144)` 状态、`LoadCardSkin`/`Pools` 完成顺序。
4. **109076 监听器行为边界**：#14（705B，ViewCtrlGameStartAnim）内部调用链（语音开关/玩家信息刷新）仅还原了源码文本，未做下游调用图。
5. **CardWidgetResLoadTasks 细节**：`LoadCardSkin` 与 `Pools.Create` 内部资源列表、失败/重试路径待追踪。
6. **183 个无监听事件 / Stage217/219/211/215-216 缺口**：沿用 Stage223 未决清单（`Stage223_Unresolved_Items.csv`）。
7. **归档**：本 kit 位于 `scratch/stage224_kit/`；尚未上传 GitHub（如需要可按 Stage220–223 相同方式归档到 `recovery_stages/stage224/`）。

## 11. 交付文件清单（scratch/stage224_kit/）

- `README.md`
- `inputs/Stage224_Input_Sources.json`
- `tools/stage224_restore.py`、`tools/test_stage224_tools.py`
- `analysis/stage224/Stage224_Progress_Report.md`（本文件）
- `analysis/stage224/Stage224_Source_Index.csv`（32 行）
- `analysis/stage224/Stage224_Listener_Source_Map.csv`（16 行）
- `analysis/stage224/Stage224_SetLoadDefs_Caller_Trace.csv`（8 行）
- `analysis/stage224/Stage224_Machine_Summary.json`
- `analysis/stage224/Stage224_Test_Results.json`
- `restored/modules/`（10 个 `.module.js`）
- `restored/methods/`（5 个 `.method.js`：`event_bus/`2、`module144/`2、`newbie/`1）
- `restored/listeners/`（16 个 `109076_*.method.js`）
- `restored/newbie/g_w_U_3713_emit_site.excerpt.txt`
