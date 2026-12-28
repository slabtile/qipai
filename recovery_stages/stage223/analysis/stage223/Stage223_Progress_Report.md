# Stage223：AsyncLoad 动态事件语义与消费者深度还原报告

> 生成方式：`tools/analyze_stage223.py` 读取 Stage222 真实运行时 P3 采集、Stage221 交叉表、Stage218 191 行覆盖表和 47 个 wxapkg 解包副本，自动生成全部 CSV/Mermaid 交付物。  
> 本阶段未修改手机小游戏包、未重新部署 LSPosed 模块、未覆盖 Stage220/221/222 原始资料；手机侧保持 Stage222 结束状态（模块已卸载、微信已 force-stop、设备生成 JSON 已删除、SELinux Enforcing、`_-1565087784_482.wxapkg` 哈希未变）。

## 1. 基线、范围与证据分级

### 1.1 基线（只读复用，不改动）

- Stage222 真实采集：`stage222-runtime-my7101jd-1`，采集时间 `2026-12-28T16:39:14.377+08:00`，`data_origin=wechat_runtime`，`observer.technique_verified=True`，PID `18692`，`module_js_sha256=1696afbb50b118690cdbcf81cb8d00575e5b13cccbb32f995e1826d058783758`。
- 目标模块 JS 解包副本 SHA-256 与 P3 运行时哈希一致：`1696afbb50b118690cdbcf81cb8d00575e5b13cccbb32f995e1826d058783758`（match=`True`）。
- `_-1565087784_482.wxapkg` SHA-256：`49ee32230a578ee155ecdd28cc48ed0304931c46dc224d8aa3675784bc9477b3`（与 Stage222 基线一致=`True`）。
- Stage221 191 行交叉表、Stage218 191 行覆盖表、Stage222 validator/P3 原始采集、Stage220/221 fixtures 全部保持原样，仅作为输入读取。
- Stage223 新增全量解包副本：`scratch/stage223_p1/extracted/`（47 个包，85 个文件，49 个 JS，约 26751946 字节 JS），用于全树字面量扫描；不写入手机。

### 1.2 证据等级约定

- **A（静态源码证据）**：来自 wxapkg 解包 JS / webpack 模块表 / Schema 定义 / 既有 Stage218/221 静态产物。
- **B（真实运行时证据）**：来自 Stage222 真机 P3 采集 `DDZ_Stage222_P3_Real_Capture.json`（`data_origin=wechat_runtime`）。
- **C（静态 + 运行时相互印证）**：静态逻辑推导结果与 P3 真实字段/ID/资源列表一致。
- **D（推测或缺少证据）**：只有静态字段形状、命名或间接线索，缺少直接消费者/运行时行为/业务日志支撑；本报告不把 D 当作已确认语义。

## 2. 本阶段实际完成的工作

1. 全量解包并扫描 47 个 wxapkg 的 49 个 JS，统计 `3713`、`331047/331048/331049`、`109076` 的字面量与上下文。
2. 定位 `3713` 的网络生产者、Schema、无静态监听、Newbie 包独立全局总线 `g.w.U(3713)`、动态生成 ID `331049`、34 个资源依赖与门控逻辑。
3. 定位 `109076` 的 TSDK 房间事件生产者、本地模拟器生产者、`GameEvent` 参数结构、非 PurePB 属性、动态生成 ID `331048`、16 个静态监听器及其 payload 使用情况。
4. 将 Stage222 P3 真实采集与 Stage211–222 既有结论逐项交叉，区分 A/B/C/D。
5. 建立 90 行动态事件关系表（含 2 个事件→生成事件、2 个门控、16 个 109076 监听器、68 个生成事件→资源、2 个 3713 无监听器总线项）和 Mermaid 关系图。
6. 扩大覆盖：对 183 个无静态监听且无门控的 PurePB 事件逐条建未决项；识别高优先级本地总线线索 40 条；修正 Stage218 对 Newbie 包全局总线 emit 的漏计；记录 Stage217/Stage219/Stage218 间接转发缺口。
7. 新增可重复执行分析工具与自测：`tools/stage223_lib.py`、`tools/stage223_rows.py`、`tools/analyze_stage223.py`、`tools/stage223_report.py`、`tools/test_stage223_tools.py`。

## 3. 任务1：3713 事件完整追踪

### 3.1 生产者清单

| 生产者 | 总线/路径 | 证据 | 说明 |
|---|---|---|---|
| `GameSvrMsgDispatcher.OnGameSOMsg` / `OnRawGameSOMsg`（module 67313） | Framework ECenter 调度链 | A（静态） | PurePB 外层 case 3713 经 `SOMsgType2EventID(3713)=3713`（identity，断言 `<10000`）进入 `OnGameSvrMsg(3713,msg,errNo)`；`OnRawGameSOMsg` 常规路径转 `OnGameSOMsg`。P3 未直接观测到 3713 派发。 |
| `AsyncLoadEventHook.addSplitMsgs`（module 7639） | 动态生成内部事件 331049 | A + B/C | 不是业务生产者，而是把 `T` 中的 3713 注册为 split-map 源事件，分配 `EvtID=331049`，`AddSplitMsg(3713,[331049,3713])`，并在 `onEvent(331049)` 上绑定资源门控回调。P3 真实捕获到该映射。 |
| `NewbieAndBackflow.CtrlNewbieAndBackflow.TTc`（包 `_-1117166294_482`） | 全局遗留 `GameGlobal.txHappy.w`（`g.w.U(3713)`） | A | 同数值 3713 但**不同事件总线**：活动下线分支调用 `g.w.U(3713)`，无 payload；全树无任何 `.on(3713)`/`this.onEvent(3713)` 监听器。语义只能推断为活动下线 UI 信号（D）。 |

### 3.2 消费者清单

| 消费者 | 类型 | 证据 | 说明 |
|---|---|---|---|
| `AsyncLoadEventHook.bindDependencyEvent(entry,3713)` -> `onEvent(331049, cb)` | 生成事件门控消费者 | A + B/C（注册） | 回调遍历 34 个资源定义，`IsResLoadFinish(def)==false` 时 `PauseForever(LoadGameRes=144)`，逐个 `WaitForLoadComplete`，全部完成 `Resume(144)`。P3 只证明映射/资源列表，未观测回调执行。 |
| Framework ECenter 上的 3713 直接监听器 | 业务/UI 消费者 | A（扫描） | **0 个**字面量监听器；Stage218 行 `network_eventbus_listener_count=0`，Stage221 标记 `async_gate_only_no_static_business_listener`。 |
| `AsyncLoadEventHook.dispose` | 清理逻辑 | A | 遍历 `m_map` 键并 `RemoveSplitMsg(3713)`，移除动态 split 映射。 |

**结论**：3713 属于 **PurePB 网络事件（有独立 schema，12 字段）**，同时被 AsyncLoad 动态门控挂接为 **async_gate_only_no_static_business_listener**；直接业务监听器静态为 0，生成事件 331049 的消费者是异步资源门控，不读取 3713 payload。Newbie 包 `g.w.U(3713)` 是独立全局总线上的同 ID 碰撞，不得与网络 3713 合并。

### 3.3 331049 映射来源（完整流转）

1. Stage222 P3 捕获 `SetLoadDefs(d,c,g,S,T)`：`async_load_mode=true`，`event_id_begin=331047`，`event_id_end=331067`，`dependent_on_events_parameter=[109076,3713]`，34 个 `async_load_definitions`。
2. `module 144` 在 async 模式执行 `d.forEach(v=>v.dependentOnEvents=T)`，每个定义 `dependentOnEvents=[109076,3713]`。
3. 构造 `new h.m(d,g,S)`（module 7639 AsyncLoadEventHook），`m_useEvtID=this.m_evtBegin=331047`。
4. `init() -> bindAllEvents() -> addSplitMsgs()` 遍历 34 个定义：
   - 第一个依赖 109076：`n=++m_useEvtID` -> **331048**，`m_map.set(109076,{EvtID:331048,ResList:[...]})`，`G.c.Instance.AddSplitMsg(109076,[331048,109076])`；
   - 第二个依赖 3713：`n=++m_useEvtID` -> **331049**，`m_map.set(3713,{EvtID:331049,ResList:[...]})`，`AddSplitMsg(3713,[331049,3713])`；
   - 后续定义命中 `m_map.has(r)`，只把定义 push 进已有 `ResList`，不再分配新 ID。
5. `bindAllEvents()` 再对 `m_map` 每个条目执行 `bindDependencyEvent(entry, r) -> this.onEvent(entry.EvtID, cb)`，因此 3713 绑定的是 **331049**。
6. P3 真实 `generated_split_map` 精确输出 `3713 -> 331049`（`resource_count=34`），与静态分配公式完全一致（C）。JS 全树无字面量 `331047/331048/331049`（0 命中），证明 331049 是纯动态生成，不是配置表/别名表映射。

### 3.4 依赖关系表（P3 真实资源定义）

| 源事件 | 生成事件 ID | 资源数 | P3 实际资源数 | 类型分布 |
|---|---:|---:|---:|---|
| 109076 | 331048 | 34 | 34 | prefab 23 / view 10 / task 1 |
| 3713 | 331049 | 34 | 34 | prefab 23 / view 10 / task 1 |

- 34 个定义完全相同且顺序一致：`prefab 23 / view 10 / task 1`。
- 10 个 view：`ViewCtrlTopTitleInGame`、`ViewCtrlDouXianBeanAnim`、`ViewCtrl2DPlayerChatBubbles4PDouXian`、`ViewCtrlInteractiveEmojFly`、`ViewCtrlDouXianMatchMakingDisplayLayer`、`ViewCtrlDouXianCurrentRoundTop`、`ViewCtrlBottomTipsDouXian`、`ViewCtrlDouXianCardTypeAnim`、`ViewCtrlDouXianDouFaLayer`、`ViewCtrlDouXianRoundStartLayer`。
- 23 个 prefab：`PlayingDLC/DouXian/UI/Playing/PanelDealCardHeap.prefab`、`PlayingDLC/DouXian/UI/EnterRoom/Panel_TableInfo_inner.prefab`、`PlayingDLC/Common/UI/EnterRoom/PanelStartGame.prefab`、`PlayingDLC/DouXian/UI/Playing/PlayBackDouXian.prefab`、`PlayingDLC/DouXian/UI/Playing/PlayingDibuDouXian.prefab`、`PlayingDLC/DouXian/UI/Playing/PanelWaterMark.prefab`、`PlayingDLC/Common/UI/Mahjong2DGameStart/Mahjong2D_GameStart.prefab`、`PlayingDLC/Common/Scene/InGame3DHalfAvatar/InGame3DAvatar.prefab`、`PlayingDLC/Common/Scene/LightShadow/Avatarduiju_Light.prefab`、`PlayingDLC/DouXian/UI/Playing/PanelSelfCardTips.prefab`、`PlayingDLC/DouXian/UI/Playing/PanelRoomTicket.prefab`、`PlayingDLC/Common/UI/EnterRoom/SelfTrustAreaRoot.prefab`、`PlayingDLC/Common/UI/InGamePlayerInfo/Panel2DPlayerInfo4p.prefab`、`PlayingDLC/Common/UI/InGamePlayerInfo/Panel3DPlayerInfo4P.prefab`、`PlayingDLC/DouXian/UI/Playing/PanelDouXianSelfGiveCardBtns.prefab`、`PlayingDLC/DouXian/UI/Playing/ButtonNextGame.prefab`、`PlayingDLC/DouXian/UI/Playing/Panel_chupai_self.prefab`、`PlayingDLC/DouXian/UI/Playing/Panel_chupai_other.prefab`、`PlayingDLC/DouXian/UI/Playing/PanelPlayerStatusAll.prefab`、`PlayingDLC/SubCommon/UI/ClassicEnterRoom/2D/Panel_Ready_4_2D.prefab`、`PlayingDLC/DouXian/UI/Playing/PanelStartComparingCards.prefab`、`PlayingDLC/DouXian/UI/Playing/ViewCtrlCardLeftRoot3D.prefab`、`PlayingDLC/DouXian/UI/Playing/PanelPlayerDeDaoYinRen.prefab`（按 P3 `resources[]` 顺序）。
- 1 个 task：`CardWidgetResLoadTasks`（module 7639 仅按 `description` 记录；其内部加载任务实现未在 Stage223 定位，D）。
- 门控动作：`PauseForever(LoadGameRes=144)` 挂起调度器消息队列，`WaitForLoadComplete(def,cb)` 每完成一个从待完成数组移除，最后一个完成时 `Resume(144)`。`LoadGameRes=144` 在 `PauseForever` 白名单内。

### 3.5 3713 完整调用链

```text
[网络侧] Game Server PurePB outer case 3713
  -> OnGameSOMsg / OnRawGameSOMsg (module 67313)
  -> SOMsgType2EventID(3713) = 3713 (identity)
  -> OnGameSvrMsg(3713, msg, errNo)
  -> SplitGameSvrMsgIfNeed(3713, msg, errNo)
       m_eventSplitMap.get(3713) = [331049, 3713]  (由 AsyncLoadEventHook 动态注册)
       -> OnGameSvrMsgInternal(331049, msg, errNo) -> queue -> DispatchMsg -> ECenter.emit(331049,...)
       -> OnGameSvrMsgInternal(3713, msg, errNo)  -> queue -> DispatchMsg -> ECenter.emit(3713,...)
  -> 3713: Framework ECenter 0 个静态监听器
  -> 331049: AsyncLoadEventHook.bindDependencyEvent 回调
       -> 34 个 def: IsResLoadFinish(def) == false 的进入待完成数组
       -> 非空: PauseForever(LoadGameRes=144)
       -> 每个 def WaitForLoadComplete(def, cb); 全部完成 -> Resume(144)
```

### 3.6 3713 payload 字段（module 31633）

| tag | 字段 | 类型 | 备注 |
|---:|---|---|---|
| 1 | `SceneID` | int32 | wire tag 8 |
| 2 | `RoundID` | string | wire tag 18 |
| 3 | `MyChair` | int32 | wire tag 24 |
| 4 | `Section` | int32 | wire tag 32 |
| 5 | `RemainGiveTime` | int32 | wire tag 40 |
| 6 | `ReadyRechargeFlag` | bool | wire tag 48 |
| 7 | `LeftRechargeTimeout` | int32 | wire tag 56 |
| 8 | `TurnIdx` | int32 | wire tag 64 |
| 9 | `ReplayInfo` | repeated ReplayInfo | wire tag 74; Trust/PlayStatus/RoundUin/AccountType/ClientType/HandCardNum/GiveCardNum/DiscardCardNum/LastTurnShuangSha/GiveCards |
| 10 | `HandCard` | CardGroup | wire tag 82; module 3546 {cards[],cardType,cardMaxLevel} |
| 12 | `DiscardCards` | CardGroup | wire tag 98; module 3546 |
| 13 | `RecordGiveCards` | repeated RecordGiveCards | wire tag 106; Chair/Rank/ZoneCards:CardGroup[] |

**语义判定与证据等级**：字段结构呈现“牌局/牌桌状态快照”形态（场景、轮次、座位、阶段、出牌倒计时、回合索引、回放信息、手牌/弃牌/记牌），但**没有静态业务监听器、没有运行时 payload 样本、没有场景/阶段日志直接绑定**。因此仅能确认其为“PurePB Schema 事件，带快照式字段，并挂接 async 资源门控”，**不能确认具体业务阶段（资源加载/场景切换/初始化/断线重连等）**；语义判定为 **D（未确定）**。

## 4. 任务2：109076 事件追踪

### 4.1 来源与生产者

| 生产者 | 路径 | 证据 | 说明 |
|---|---|---|---|
| TSDK 房间通知回调（module 25143） | `OnRoomNotify(z, Se)` -> `GameEvent[EventID=5]` -> `OnGameStart(z, Be)` -> `OnGameSvrMsg(109076, Be, undefined)` | A（静态） | `z==0` 才派发；`Se` 解码为 RoomNotify/GameEvent 结构；P3 未观测到该触发日志。 |
| 本地房间模拟器（module 21920 区域） | `NotifyGameStart()` -> `NotifySimpleRoomEvent(5)` -> 构造 `GameEvent{EventID:5,PlayerID:-1,RoomID,TableID,SeatID:-1}` -> `NotifyRoomEvent` -> `OnRoomNotify` | A（静态） | 说明 109076 不是 PurePB 协议事件，且同一内部事件可由本地模拟器合成。 |

### 4.2 参数结构（module 22036 GameEvent）

- `GameEventNum: int32`
- `GameEvent: repeated { EventID:int32, PlayerID:int32, RoomID:int32, TableID:int32, SeatID:int32, OtherInfoNum:int32, OtherInfo:TLV[] }`
- 109076 分支取 `EventID=5`（`case 5: this.OnGameStart(z, Be)`），payload 为对应 `GameEvent` 对象。
- 109076 **不在** 191 个 PurePB Schema 中；Stage221 明确 `dependency_event_ids_not_in_purepb_schema=[109076]`；Stage218 191 行也没有 109076。**没有独立协议 Schema**，只有上述本地结构定义。

### 4.3 生产者/消费者、参数使用与分类

| 项 | 结果 | 证据 |
|---|---|---|
| 是否网络事件 | 否（非 PurePB 协议）；原始触发可来自 TSDK RoomNotify 回调，但派发事件 109076 是本地内部事件 | A/B |
| 是否本地内部事件 | 是（GameSvrMsgDispatcher/ECenter 上的本地事件 ID，109076） | A/B |
| 生成事件 ID | 331048（P3 真实 `generated_split_map`，34 资源） | B/C |
| 静态直接监听器 | **16 个**，分布在 14 个模块（4 service + 2 controller + 10 view） | A |
| payload 字段读取 | 16 个 handler **全部不读取** `EventID/PlayerID/RoomID/TableID/SeatID/OtherInfoNum/OtherInfo`（无参或忽略参数） | A |
| 门控消费者 | `AsyncLoadEventHook.bindDependencyEvent` onEvent(331048) -> 34 defs -> PauseForever(144)/WaitForLoadComplete/Resume(144) | A/B（仅注册） |
| 运行时触发 | P3 仅观测到 109076 作为 `dependent_on_events_parameter` 与 split-map 源；未观测到 OnGameStart/OnRoomNotify EventID=5 触发 | B/D |

### 4.4 16 个静态监听器清单（全部在 `_-1565087784_482` ModuleInGameBase）

| # | module | handler | 类型 | 视图/服务 | 行为（均不读 payload） |
|---:|---:|---|---|---|---|
| 1 | 26476 | `OnEventTSDKStartGame` | service | share-card controller (class l, adapter user) | if IsShareStart then RequestShareCard(5); does not read payload |
| 2 | 75176 | `OnEventResetLuckyGuardTimes` | service | LuckyGuard items controller (class f) | ResetLuckyGuardHasBoughtTimes(); does not read payload |
| 3 | 6159 | `OnEventTSDKStartGame` | service | in-game broadcast/game-start controller (class o) | TryTriggerBroadcast(); does not read payload |
| 4 | 39617 | `OnEventTSDKStartGame` | service | presence/session state controller (class D) | setStateAsBusy(); does not read payload |
| 5 | 48755 | `OnEventStartMatching` | controller | in-game root/UI controller (class Ye) | resetUI(); does not read payload |
| 6 | 95795 | `OnEventTSDKStartGame` | controller | in-game root UI controller (class Lt) | ViewChairAuto -> m_vcReadyImgs.ShowImg(_,false); does not read payload |
| 7 | 33464 | `OnEventStartMatching` | view | ViewCtrlCardLeftRoot | HideAll(); does not read payload |
| 8 | 7767 | `OnEventGameStart` | view | ViewCtrlPlayingTopMidBase | if IsCurPlayingStage() && SceneBaseInfoIsReady() then ShowTopMid(); does not read payload |
| 9 | 22534 | `OnEventStartMatching` | view | ViewCtrlCardContainer / ViewCtrlSelfHandCard | m_cardContainer.Clear(); does not read payload |
| 10 | 96083 | `OnEventStartMatching` | view | ViewCtrlSelfPreGiveCard | ClearPreGiveCardClick(); m_preGiveCardContainer.Clear(); does not read payload |
| 11 | 24563 | `OnEventTSDKStartGame` | view | ViewCtrlSocialTeamFriendInvite | Show(false); does not read payload |
| 12 | 74518 | `OnEventTSDKStartGame` | view | ViewCtrlSocialTeamPlayerInfoInGame | Show(false); does not read payload |
| 13 | 11683 | `OnEventTSDKStartGame` | view | ViewCtrlSocialTeamPopChangeSeatInGame | CancelTimerAndClose(); does not read payload |
| 14 | 21920 | `OnEventTSDKStartGame` | view | ViewCtrlGameStartAnim | m_objGameStart.SetActive(true); play Sound/Special/Special_match_game_start.ogg (unless Gxfc voice condition); PauseForTime(MjpGameStart, clip length); hide after clip; does not read payload |
| 15 | 21920 | `OnEventStartGame` | view | ViewCtrlInGameRuleTipsBtn | start(); does not read payload |
| 16 | 21920 | `OnEventTSDKStartGame` | view | ViewCtrlPlayerInfoPieceChairCtrl | RefreshPlayerInfo(); does not read payload |

**未确定事项（D）**：109076 的运行时 payload 实际内容、`EventID=5` 与 `OtherInfo` TLV 使用、16 个监听器在真实触发时的执行顺序、门控是否实际暂停/恢复，均缺少运行时直接证据；`payload` 被完整传递但所有静态监听器忽略，其设计意图（统一通知签名/兼容 C# TSDK 回调）不能作为已确认结论。

## 5. 任务3：真实运行时与静态源码交叉关联（A/B/C/D）

| 关联阶段 | 静态证据 A | 运行时证据 B | 相互印证 C | 推测/缺口 D |
|---|---|---|---|---|
| Stage211 ModelCard 状态/事件流 | 当前工作区缺少 Stage211 产物，未直接关联 3713/109076 | 无 | 无 | 未复核，保留未决 |
| Stage212 GameSvrMsgDispatcher | 67313 队列/split/dispatch/ECenter.emit 完整 | P3 证明动态 split 注册执行（331048/331049） | 静态 split 算法与 P3 生成 ID/范围一致 | 实际派发与 pause/resume 未观测 |
| Stage213 PurePB Schema | 191 事件；3713 module 31633 12 字段；109076 不在表内 | P3 依赖列表 [109076,3713] | 3713 schema + crosswalk + P3 一致 | 3713 无业务名；109076 无 PurePB schema；无 live payload |
| Stage214 事件订阅 | 16 个 109076 监听器；3713 0 个静态监听器 | P3 仅证明门控 onEvent 注册 | 16 监听器 + gate 映射与静态代码一致 | 运行时订阅/间接监听未观测；16 监听器忽略 payload |
| Stage215–216 Legacy Value 字段解码 | 当前工作区缺少产物 | 无 | 无 | 3713/109076 字段未做 Legacy 解码验证 |
| Stage217 业务消费者 | 109076 16 个消费者静态枚举；3713 0 个 | 无 | 与 producer/split 映射一致 | Stage217 产物缺失；3713 12 字段无消费者；payload 未用 |
| Stage218 网络消息→监听器 | 191 行：7 直接监听、184 无字面量监听；Stage223 修正 Newbie 全局总线 emit 漏计 | P3 crosswalk 命中 3713 | 7 direct / 1 gate-only / 183 no-listener-or-gate 对齐 | 间接转发/变量注册未证实；Stage218 静态覆盖存在漏计 |
| Stage219 WaitManager | WaitManager module 55886 仅处理配置下载等待与 `waitForEventsEmit`；AsyncLoad 用 dispatcher `PauseForever(144)` | 无 | 两套等待机制静态分离 | Stage219 覆盖清单缺失，非覆盖事件无法枚举 |
| Stage220 AsyncLoadEventHook | module 144/7639/86939/67313 静态链完整 | P3 真实 SetLoadDefs 捕获（mode true，range 331047–331067，34 defs，2 split maps） | 静态 pre-increment 公式精确复现 331048/331049 与 34 资源 | SetLoadDefs 调用方 0 静态调用点；门控执行未观测 |
| Stage221 PurePB 监听覆盖 | 191 行：7 direct、1 gate-only(3713)、183 无监听无门控；ID 范围合法 | P3 crosswalk 真实重跑命中 3713→331049；109076 不在 191 | 3713 行与真实采集一致 | 183 事件缺运行时证据；覆盖率仍不足 |
| Stage222 真实运行时采集 | validator valid=1 invalid=0 stage221_compatible=1 real_runtime=1；模块 JS 哈希一致 | captures=1，PID 18692，mode true，dependent [109076,3713]，34 defs（prefab 23/view 10/task 1），2 split maps | P3 资源列表与 7639 静态门控资源定义一致 | P3 仅捕获注册瞬间；无派发/监听执行/payload/暂停恢复/场景切换 |
| Stage223 3713 深度追踪 | 网络生产者、schema、Newbie 独立总线 emit、0 静态 Framework 监听、331049 gate | P3 仅注册映射 | 3713→331049 + 34 资源静态/真实一致 | 业务语义、SetLoadDefs 调用方、全局总线 3713 意图未定 |
| Stage223 109076 深度追踪 | TSDK EventID=5 生产者、本地模拟器、GameEvent 结构、16 监听器忽略 payload、331048 gate | P3 仅注册映射 | 109076→331048 + 34 资源静态/真实一致 | 运行时触发/payload/监听执行顺序未观测 |

**统计**：Stage218 共 191 个 PurePB 事件，其中直接监听 7 个、无字面量监听 184 个；Stage221 中 3713 为唯一 async gate-only；剩余 **183** 个事件既无静态网络监听也无 P3 门控证据，已逐条列入 `Stage223_Unresolved_Items.csv`。Stage221 机器汇总 `static_direct_listener_count=7`、`purepb_events_without_static_listener_or_gate=183`。

## 6. 任务4：动态事件关系图

- 交付：`Stage223_Event_Flow.mmd`（Mermaid flowchart）与 `Stage223_AsyncLoad_Event_Relations.csv`（90 行）。
- 关系覆盖：生产者 → 事件 ID → dispatcher split → Framework ECenter 派发 → 门控消费者 / 直接监听器 → 资源加载状态（34 个定义逐个成行）。
- 严格分类：
  - **网络事件（PurePB）**：3713（outer case 3713，schema module 31633）；网络生产者 module 67313。
  - **本地 TSDK/房间事件**：109076（RoomNotify GameEvent EventID=5 解码后转本地派发；也可由本地模拟器合成）。
  - **本地 UI/业务事件**：109076 的 16 个监听器（resetUI、清空牌容器、隐藏组队邀请、隐藏准备图、播放开局动画等）；3713 无静态业务监听。
  - **异步加载门控事件**：动态生成的 331048（109076）与 331049（3713），由 `AsyncLoadEventHook.addSplitMsgs` 生成，`bindDependencyEvent` 消费。
  - **内部生成事件**：331048/331049 属于运行期分配的 split 事件 ID（范围 331047–331067，本场景仅用 2 个）。
  - **定时器/任务调度事件**：本阶段未发现独立的定时器事件 ID；`ViewCtrlGameStartAnim` 使用 `PauseForTime(MjpGameStart, clip length)` 属于 UI 定时暂停（不是事件 ID），`CardWidgetResLoadTasks` 是资源加载 task 定义，归入资源加载状态，不与网络/本地事件混类。
  - **独立遗留总线**：Newbie `g.w.U(3713)` 走 `GameGlobal.txHappy.w`，与 Framework ECenter 分离；图中单独子图表示，避免同 ID 误合并。

## 7. 任务5：扩大还原覆盖范围的结果

### 7.1 Stage221 交叉表中其他无静态业务监听的事件

- 除 3713（唯一 gate-only）外，183 个事件无静态网络监听且未出现在 P3 依赖/门控中，已全部写入 `Stage223_Unresolved_Items.csv`。
- 其中 **40** 个存在本地总线线索（Stage218 `local_ECenter_listener_count_same_numeric_id>0` 或 `local_g_w_emit_hits_same_numeric_id>0`，或 Stage223 在 Newbie 包发现 `g.w.U` emit），优先级标为 high；其余标为 low。高优先级前 40 行：

| event_id | schema_module | local_ECenter listeners | Stage218 g_w hits | Stage223 Newbie emit |
|---:|---:|---:|---:|---|
| 3506 | 99308 | 1 | 5 | no |
| 3509 | 99308 | 1 | 1 | no |
| 3701 | 31633 | 0 | 0 | yes |
| 3706 | 31633 | 0 | 0 | yes |
| 3709 | 31633 | 0 | 0 | yes |
| 3711 | 31633 | 1 | 14 | no |
| 3712 | 31633 | 0 | 0 | yes |
| 3717 | 31633 | 0 | 0 | yes |
| 3804 | 73466 | 2 | 1 | no |
| 3805 | 73466 | 2 | 1 | no |
| 3807 | 73466 | 1 | 2 | no |
| 3808 | 73466 | 1 | 2 | no |
| 3818 | 73466 | 1 | 1 | no |
| 3819 | 73466 | 1 | 7 | no |
| 3901 | 51746 | 1 | 1 | no |
| 3906 | 51746 | 1 | 1 | no |
| 3908 | 51746 | 2 | 1 | no |
| 3911 | 51746 | 1 | 1 | no |
| 3912 | 51746 | 1 | 5 | no |
| 4001 | 71231 | 1 | 4 | no |
| 4003 | 71231 | 1 | 1 | no |
| 4004 | 71231 | 1 | 1 | no |
| 4005 | 71231 | 1 | 2 | no |
| 4007 | 71231 | 1 | 1 | no |
| 4008 | 71231 | 1 | 1 | no |
| 4009 | 71231 | 1 | 2 | no |
| 4011 | 71231 | 1 | 1 | no |
| 4012 | 71231 | 1 | 1 | no |
| 4013 | 71231 | 1 | 2 | no |
| 4015 | 71231 | 1 | 1 | no |
| 4018 | 71231 | 1 | 2 | no |
| 4020 | 71231 | 1 | 1 | no |
| 4021 | 71231 | 1 | 0 | no |
| 4107 | 56188 | 1 | 4 | no |
| 4109 | 56188 | 1 | 2 | no |
| 4110 | 56188 | 2 | 1 | no |
| 4111 | 56188 | 1 | 1 | no |
| 4112 | 56188 | 1 | 1 | no |
| 4113 | 56188 | 1 | 1 | no |
| 4114 | 56188 | 1 | 1 | no |

### 7.2 Stage217 未找到明确消费者的字段

- Stage217 产物不在当前工作区；Stage223 从源码侧补充：3713 的 12 个字段在全部 49 个 JS 中无直接监听消费者；109076 的 7 个 GameEvent 字段被 16 个监听器全部忽略。
- Stage218 已直接指出的未读字段：3501 `HandScoreCards` 未读；3507 `SectionID` 未读（`OnEventNotifySectionStart` 仅 `LogProtocol`）；4212 `isFinal;playerSnapshots;rankSettleInfo;settleType` 未读（`OnEventHeHePaiSetOnline` 不读 payload）。这些列为未决项。

### 7.3 Stage219 未被 WaitManager 覆盖的事件

- 当前工作区缺少 Stage219 覆盖清单，无法逐事件列举；已记录静态结构结论：`WaitManager`（module 55886，ModuleBase offset 749545）提供 `waitForCfgsReload` 与 `waitForEventsEmit`，而 AsyncLoad 门控使用 `GameSvrMsgDispatcher.PauseForever(LoadGameRes=144)`，两者不是同一机制。Stage219 清单补齐后再做差集。

### 7.4 Stage218 间接转发但缺最终消费者的消息

- 3507、4212、3501 如上；另有 35 个无直接网络监听的事件存在本地 ECenter/g.w 线索（Stage218 统计），需要后续静态调用图/运行时追踪确认是否为间接转发。

### 7.5 AsyncLoadEventHook 其他未确定语义事件/资源定义

- P3 单次 SetLoadDefs 的 `T=[109076,3713]` 仅覆盖 2 个依赖事件；`event_id_begin=331047`、`event_id_end=331067` 容量 21，仅使用 331048/331049，剩余 19 个 ID 未使用（可能用于其他场景/调用，未观测）。
- 34 个资源定义中 `CardWidgetResLoadTasks`（task，index 4）内部实现未定位；各资源加载完成顺序、`IsResLoadFinish` 运行时状态未观测。
- SetLoadDefs 静态仅 1 处定义、0 处明文调用；P3 观测到进入斗仙牌房间时调用 1 次，具体触发方（原生/C# 回调或游戏逻辑）仍未定位。
- 其他事件（如 109086/109093/109309/109345 等与 109076 相邻的本地 UI/房间事件）不在本次 109076/3713 直接链路内，未逐一展开，保留在 183 未决项或后续阶段。

## 8. 新发现的事件与字段映射

1. **3713 的新静态生产者（独立总线）**：`NewbieAndBackflow` 包 `CtrlNewbieAndBackflow.TTc` 在活动下线分支 `g.w.U(3713)`；全树 0 个监听器。这是 Stage218 未记录的本地总线 emit（Stage218 对 Newbie 包 3701/3706/3709/3712/3713/3717/3723 的 `local_g_w_emit_hits_same_numeric_id` 均为 0，Stage223 全树扫描修正为 8 个唯一 emit ID：3223/3701/3706/3709/3712/3713/3717/3723）。
2. **3713 Schema 字段级恢复**：module 31633 的 12 个顶层字段、wire tag、嵌套 `ReplayInfo`/`RecordGiveCards`、`CardGroup`（module 3546）已逐字段确认（见 3.6）。
3. **109076 生产者与 payload 映射**：`OnRoomNotify -> EventID=5 -> OnGameStart -> OnGameSvrMsg(109076, GameEvent)`；`GameEvent` 7 字段结构（module 22036）恢复；16 个监听器全部忽略 payload。
4. **动态 ID 生成规则**：`n=++m_useEvtID`，从 331047 起按 `dependentOnEvents` 首次出现顺序分配：109076→331048、3713→331049；JS 无字面量 331047/331048/331049（0 命中），P3 真实数据验证（C）。
5. **34 个异步资源定义**：prefab 23 / view 10 / task 1；所有 34 个定义 `dependentOnEvents=[109076,3713]`，两个生成事件共享同一资源列表。
6. **Stage218 未读字段**：3501 `HandScoreCards`、3507 `SectionID`、4212 全部字段；已纳入未决项。

## 9. 静态证据与真实运行时证据的区别

- **A 静态证据**：模块源码、Schema 字段、字面量监听/emit 扫描、既有 Stage218/221 静态表。能证明“代码路径存在/不存在字面量监听”，不能证明该路径在真实房间被触发。
- **B 真实运行时证据**：仅来自 Stage222 P3 真机采集（1 条 `SetLoadDefs` 记录，`data_origin=wechat_runtime`，validator `valid=1 invalid=0 stage221_compatible=1 real_runtime=1`，observer `technique_verified=true`，模块 JS SHA-256 匹配）。它证明：进入斗仙牌房间时 `SetLoadDefs` 被调用 1 次，`async_load_mode=true`，`T=[109076,3713]`，34 个资源定义，生成 `331048/331049`。它**不证明**：3713/109076 实际派发、16 个监听器执行、payload 内容、`PauseForever(144)`/`Resume(144)` 实际触发、场景切换或业务语义。
- **C 相互印证**：静态 `addSplitMsgs` 分配公式精确复现 P3 的 331048/331049 与 34 资源列表；Stage221 交叉表 3713 行与 P3 一致。
- **D 未确定/推测**：3713 业务语义、SetLoadDefs 调用方、Newbie 全局总线 3713 意图、109076 运行时触发与 payload 实际消费、门控实际执行、183 个无监听事件、Stage217/219/211/215-216 缺口等。本报告没有把 D 写成已确认结论。

## 10. 自测结果

- 自测脚本：`tools/test_stage223_tools.py`；测试输出：`analysis/stage223/Stage223_Test_Results.json`。
- 覆盖内容：输入与哈希校验（P3 真实数据/模块 JS/wxapkg 基线）、3713/109076 静态引用与监听器计数、P3 split-map/资源数/范围校验、Stage218/221 交叉计数、交付文件结构/行数/列名、Mermaid 关键节点、重复运行确定性、Stage222 validator 兼容性回归（只读调用现有 validator）。
- 实际执行结果：**11/11 通过（`passed=11`、`failed=0`、`all_passed=true`）**，详见 `Stage223_Test_Results.json`。**注意**：测试在临时目录重复生成输出并比对哈希，不改动 Stage222 原始数据。

## 11. GitHub 归档状态

- 本地 kit：`scratch/stage223_kit/`（`analysis/stage223/`、`tools/`、`inputs/`、`README.md`）。
- 已归档目录：`F:/下载/DDZ/运行/DDZ_Stage223_AsyncLoadDynamicEventRecovery_Kit/`。
- 已归档 ZIP：`F:/下载/DDZ/运行/DDZ_Stage223_AsyncLoadDynamicEventRecovery_Kit.zip`；按既定规则 **ZIP 默认不包含 `README.md`**，且不含 `__pycache__`、不包含 wxapkg/apk/Hook 模块源码。
- 归档内容：`analysis/stage223/` 全部交付物（含测试结果与机器汇总）、`tools/` 分析与自测脚本、`inputs/Stage223_Input_Sources.json`。
- 归档校验：目录与 ZIP 内交付文件逐一比对一致；Stage220/221/222 原始资料与 fixtures 未被修改。

## 12. 总体工程范围加权进度与未完成事项

### 12.1 加权进度（按实际工程范围估算，不把单次运行时采集等同于整体完成）

| 工程范围 | 权重 | 当前完成度 | 加权 |
|---|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 14.25% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 85% | 17.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 45% | 9.00% |
| D. 业务语义/状态机/UI 消费者/字段级使用（含 Stage211/217/215-216） | 20% | 25% | 5.00% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 10.00% |
| **合计** | **100%** | — | **58.25%（约 58.3%）** |

- 说明：Stage222 报告中 99.0% 是其 Stage222 可行性 kit 交付范围口径；本表按 Stage223 要求的“动态事件语义与消费者深度还原”完整工程范围重新估算，因此整体完成度约 **58.3%**，不将 P3 单条真实采集视为整体还原完成。

### 12.2 未完成事项与下一阶段工作

1. **运行时端到端验证（最高优先）**：在获得用户授权且不改手机包的前提下，下一阶段设计只读运行时观测，捕获 3713/109076 实际派发、16 监听器执行、payload 样本、`PauseForever(144)/Resume(144)` 状态与场景切换关联；当前 P3 仅捕获 SetLoadDefs 注册。
2. **SetLoadDefs 调用方定位**：静态 0 明文调用点；需要运行时调用栈/调用者观测或继续静态追踪原生/C# 桥接回调。
3. **3713 业务语义确认**：需要实际 payload 样本和业务日志/UI 状态变化；当前仅字段结构支持“牌局状态快照式”描述，语义等级 D。
4. **109076 payload 消费确认**：16 个监听器静态均忽略 payload；需要运行时确认触发链和为何保留 GameEvent payload。
5. **183 个无监听事件覆盖**：优先 40 个本地总线线索事件，其次补齐 Stage217 字段消费者、Stage218 间接转发、Stage219 WaitManager 差集（需先提供 Stage217/Stage219/Stage211/Stage215-216 产物）。
6. **资源定义语义**：定位 `CardWidgetResLoadTasks` 实现；观测 34 个资源 `IsResLoadFinish`/完成顺序及 331050–331067 未使用 ID 是否在其他场景使用。
7. **归档与复现**：保持 `Stage223_Test_Results.json` 可重复通过，后续阶段不要修改 Stage220/221/222 原始数据与 fixtures。

---

### 交付文件清单（analysis/stage223/）

- `Stage223_Progress_Report.md`（本文件）
- `Stage223_Event_3713_Trace.csv`（12 行）
- `Stage223_Event_109076_Trace.csv`（25 行）
- `Stage223_AsyncLoad_Event_Relations.csv`（90 行）
- `Stage223_Static_Runtime_Crosswalk.csv`（13 行）
- `Stage223_Unresolved_Items.csv`（193 行）
- `Stage223_Event_Flow.mmd`（69 行）
- `Stage223_Test_Results.json`
- `Stage223_Machine_Summary.json`（附加机器汇总）
