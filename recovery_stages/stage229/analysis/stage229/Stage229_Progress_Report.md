# Stage229 阶段报告：OnRoomNotify case 处理器 / 槽位暂停原因 / OtherInfo.Value 默认结构源码还原

## 0. 阶段范围与约束

**目标**：承接 Stage225（仅还原 `OnRoomNotify` 主循环与 case 5 `OnGameStart`）、Stage228（遗留 `resolveHoldReason(slotName)` 动态暂停原因）
与 Stage226（`OtherInfo` 编解码调用 `G.NF/G.aM/G.SI`），本阶段补齐：
1. module 25143 `OnRoomNotify` 的**全部其余 GameEvent case 处理器方法**（17 个）与完整 case 映射；
2. module 36050 `resolveHoldReason` 及其 `SLOT_HOLD_REASON_MAP`（8 项槽位→暂停原因）；
3. module 65333 `OtherInfo.Value` 默认消息结构 `_a`（104 字段），并记录 `gMK=Ba`/`kCg=Ma`/`V4p=$a` 体积事实。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）与基线 wxapkg 哈希；复用 Stage224 只读切片辅助函数。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–228 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；本报告中的语义说明为静态分析注记。

## 1. 还原方法与产物

- 切片：`span_at(core, expected_start, prefix)` 校验起始文本后，取 `{` 并用 `match_brace` 配对，逐一校验 `expected_len`（同时 `assert` `start == expected_start`）；
  17 个方法按 `name(args){...}`、`resolveHoldReason` 按方法名起点、`a.SLOT_HOLD_REASON_MAP={...}` 按赋值对象、`_a` 按 `function _a(){...}`。
- 校验：20 个 `.js` 切片逐一 `node --check` 通过（method 包入 `class __C {...}`；data/function 原样）；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| room_notify（25143 处理器） | 17 | 2,883 | `OnRoomNotify` 除 `OnGameStart`(Stage225) 外的全部处理器方法 |
| slot_hold（36050） | 2 | 594 | `resolveHoldReason` 88B + `SLOT_HOLD_REASON_MAP` 506B（data） |
| codec（65333） | 1 | 2,552 | `OtherInfo.Value` 默认消息 `_a`（104 字段，function） |
| **合计** | **20** | **6,029** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage229_Source_Index.csv`） |

切片清单：

| module | 符号 | 类别 | 偏移 [start, end) | 字节 | 备注 |
|---|---|---|---|---:|---|
| 25143 | `OnOtherSitdown` | method | 664644–664759 | 115 | case 3：`LogProtocol` + `z==0` 时 `DispatchTLVFromGameSvr` |
| 25143 | `OnOtherReadyResult` | method | 664759–664891 | 132 | case 7：`z==0` → `OnGameSvrMsg(109083,{ResultID,PlayerID})` |
| 25143 | `OnGameEnd` | method | 664891–665004 | 113 | case 6：`OnGameSvrMsg(109086, Se)` |
| 25143 | `OnKicked` | method | 665004–665183 | 179 | case 12：`OnGameSvrMsg(109084,{playerId,reasonId:0})` |
| 25143 | `OnOtherStandUp` | method | 665183–665541 | 358 | case 4：扫描 TLV 10013 `ExitPlayerInfo.nStandUpReason` → `OnGameSvrMsg(109084)` |
| 25143 | `OnMoneyChange` | method | 665541–665908 | 367 | case 11：扫描 TLV 10006 `PlayerMoneyChangeInfo` / 10058 `PlayerMoneyChangeInfoForGold` → `SendMoneyChangeMsg(...,0/1)` |
| 25143 | `OnOffLine` | method | 666241–666258 | 17 | case 10：空方法 `OnOffLine(z,Se){}` |
| 25143 | `OnRelogin` | method | 666258–666275 | 17 | case 9：空方法 `OnRelogin(z,Se){}` |
| 25143 | `OnAvatarChange` | method | 666275–667022 | 747 | case 23：扫描 TLV 10031 `PlayerAvatarChangeInfo` → `ChangeAvatarFromNotify`（`ViewChair==0`） |
| 25143 | `OnAvatarTeamChange` | method | 667022–667137 | 115 | case 32：`emit(109422, Se)` |
| 25143 | `OnFriendRoomClose` | method | 667137–667190 | 53 | case 20：`emit(109106, Se)` |
| 25143 | `OnSocialTeamInfoChange` | method | 667190–667248 | 58 | cases 26–29：`emit(109336, Se)` |
| 25143 | `OnPrivateRoomRenew` | method | 667248–667376 | 128 | case 22：`z==0` 时 `DispatchTLVFromGameSvr` + `emit(109107, Se)` |
| 25143 | `OnNotifyFriendRoomVote` | method | 667376–667434 | 58 | case 30：`emit(109402, Se)` |
| 25143 | `OnNotifyFriendRoomVoteResult` | method | 667434–667498 | 64 | case 31：`emit(109404, Se)` |
| 25143 | `OnNotifySocialTeamSyncInfo` | method | 667498–667560 | 62 | cases 33–34：`emit(109440, Se)` |
| 25143 | `OnPrivateRoomNeedReEnter` | method | 667560–667860 | 300 | case 35：TLV 10067 `NextSceneInfo.NextSceneID` → `emit(109110, ze)` |
| 36050 | `resolveHoldReason` | method | 271969–272057 | 88 | `(c=a.SLOT_HOLD_REASON_MAP[d])!=null?c:n.n.GiveCardAnim`（`static`） |
| 36050 | `SLOT_HOLD_REASON_MAP` | data | 273434–273940 | 506 | `a.SLOT_HOLD_REASON_MAP={...}` 8 项 |
| 65333 | `_a` | function | 3282258–3284810 | 2552 | `function _a(){return{...104 fields...}}`（`OtherInfo.Value` 默认值） |

## 2. OnRoomNotify case 映射（26 个 case 标签）

`Stage229_OnRoomNotify_Case_Map.csv`（22 行：单 case 与合并范围）：

| case | 处理器 | TLV / 效果 | 还原引用 |
|---|---|---|---|
| 3 | `OnOtherSitdown` | `LogProtocol` + `DispatchTLVFromGameSvr`（z==0） | `restored/methods/room_notify/25143_OnOtherSitdown.method.js` |
| 4 | `OnOtherStandUp` | TLV 10013 `ExitPlayerInfo` → `OnGameSvrMsg(109084)` | 同名文件 |
| 5 | `OnGameStart` | `OnGameSvrMsg(109076)`（Stage225） | `stage225_kit/restored/methods/producers/25143_OnGameStart.method.js` |
| 6 | `OnGameEnd` | `OnGameSvrMsg(109086)` | 同名文件 |
| 7 | `OnOtherReadyResult` | `OnGameSvrMsg(109083)` | 同名文件 |
| 9 / 10 | `OnRelogin` / `OnOffLine` | 空方法 | 同名文件 |
| 11 | `OnMoneyChange` | TLV 10006 / 10058 → `SendMoneyChangeMsg(...,0/1)` | 同名文件 |
| 12 | `OnKicked` | `OnGameSvrMsg(109084, reasonId 0)` | 同名文件 |
| 15 | inline | TLV 10007 `PlayerCountNormalItemChangeInfo` → `Storage.UpdateItemInfoWithTimeInner`、`emit(13026)`/`emit(109093)` | Stage225 `module_25143`（`OnRoomNotify` 已在其中） |
| 20 | `OnFriendRoomClose` | `emit(109106)` | 同名文件 |
| 21 | inline(no-op) | `break` | Stage225 `module_25143` |
| 22 | `OnPrivateRoomRenew` | `DispatchTLVFromGameSvr` + `emit(109107)` | 同名文件 |
| 23 | `OnAvatarChange` | TLV 10031 `PlayerAvatarChangeInfo` → `ChangeAvatarFromNotify` | 同名文件 |
| 24 | inline | TLV 20014 `UpdateTransparentInfo` → `emit(109094)` | Stage225 `module_25143` |
| 25 | inline | TLV 10060 `RelationRoomServerInfo` → `SetRoomInfoRoomNum` + `emit(109095)` | Stage225 `module_25143` |
| 26–29 | `OnSocialTeamInfoChange` | `emit(109336)` | 同名文件 |
| 30 / 31 | `OnNotifyFriendRoomVote` / `...Result` | `emit(109402)` / `emit(109404)` | 同名文件 |
| 32 | `OnAvatarTeamChange` | `emit(109422)` | 同名文件 |
| 33–34 | `OnNotifySocialTeamSyncInfo` | `emit(109440)` | 同名文件 |
| 35 | `OnPrivateRoomNeedReEnter` | TLV 10067 `NextSceneInfo.NextSceneID` → `emit(109110, ze)` | 同名文件 |

- case 标签数 **26**（3,4,5,6,7,9,10,11,12,15,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35）；处理器方法 18 个（`OnGameStart` Stage225 + 17 个本阶段）；
  内联 TLV 3 个（15/24/25）+ no-op 1 个（21）留在 Stage225 的 `OnRoomNotify`（模块 25143 整体已在 Stage225 还原）。
- 25143 全部 `GetTLVValueByType` 类型：10007、10060、10063、10067、20014；其中 `OnRoomNotify` 内联使用 10007/20014/10060，处理器使用 10013/10006/10058/10031/10067。
- 通知事件输出：109083（4 个 case 路径）、109084（kicked/standup）、109086、109076（Stage225）、109093/109094/109095/109106/109107/109110/109336/109402/109404/109422/109440/13026。

## 3. 槽位暂停原因（module 36050）

```js
// 36050 WaitForAnimationOp
static resolveHoldReason(d){var c;return(c=a.SLOT_HOLD_REASON_MAP[d])!=null?c:n.n.GiveCardAnim}
a.SLOT_HOLD_REASON_MAP={
  [r.k.WAIT_NVWA_SKILL_GIVE_ANIM]:n.n.HeroCardLianShiBuTianAnim,       // 165
  [r.k.WAIT_NVWA_LIANSHI_ANIM]:n.n.HeroCardLianShiBuTianAnim,          // 165
  [r.k.WAIT_NVWA_FINAL_CARDTYPE_ANIM]:n.n.HeroCardLianShiBuTianAnim,   // 165
  [r.k.WAIT_ZHOUYU_FIRE_ANIM]:n.n.HeroCardChiKongLieYanAnim,           // 171
  [r.k.WAIT_ZHOUYU_FINAL_CARDTYPE_ANIM]:n.n.HeroCardChiKongLieYanAnim, // 171
  [r.k.WAIT_LIBAI_GIVE_ANIM]:n.n.HeroCardLiBaiLuoBiChengZhangAnim,     // 167
  [r.k.WAIT_XIXI_POISON]:n.n.FightSkillXiXiBianXingShiJi,              // 74
  [r.k.WAIT_XIAOQIAO_INFECT]:n.n.FightSkillXiaoQiao                    // 75
}
```

- 8 项映射到 5 个原因；`r.k` 为槽位枚举（`WAIT_*`），`n.n` 为 67313 暂停原因枚举（Stage227 379 项）。
- `WaitForAnimationOp.execute`（Stage228 切片 `restored/methods/gameplay/36050_execute.method.js`）：
  `let c=a.resolveHoldReason(this.slotName); if(!n.c.Instance.IsPauseBy(c)) ...`；等待超时 `m_timeoutMs`。
- Stage228 的遗留 D 项（`resolveHoldReason` 动态原因）至此闭合为 A（静态源码）。

## 4. OtherInfo.Value 默认结构（module 65333）

- `_a`：`function _a(){return{AppointmentKey:void 0,CompeteBuffer:void 0,TDR2PBTClientInfo:void 0,MatchTickKey:void 0,DeviceID:void 0,...,NextSceneInfo:void 0}}`，
  共 **104 个字段**（2,552B）。首字段 `AppointmentKey/CompeteBuffer/TDR2PBTClientInfo/MatchTickKey/DeviceID/GameSvrIPPort/PrivateRoomConfigInfo/...`；
  末字段 `.../PlayerAvatarTeamChangeInfo/NtfSocailTeamInfoSyncInfo/NtfUpdateCamInfo/FarmTLVPBInfo/NextSceneInfo`。
- 与 Stage229 相关的字段存在：`PlayerCountNormalItemChangeInfo`（case 15）、`UpdateTransparentInfo`（case 24）、`RelationRoomServerInfo`（case 25）、`NextSceneInfo`（case 35）、
  `PlayerAvatarChangeInfo`（case 23）、`ExitPlayerInfo`（case 4）、`PlayerMoneyChangeInfo`（case 11）等。
- **未切片的实际编解码**（module 65333，204,357B；导出 `gMK:()=>Ba, kCg:()=>Ma, V4p:()=>$a`）：`Ba` 52,832B、`Ma` 68,333B、`$a` 37,126B——单函数体积过大，仅记录为事实（F-08）；
  其与 Stage226 module 1584 的 `aM/SI/NF` 调用关系已在 Stage226 确认（`(0,C.gMK)` / `(0,C.kCg)` / `(0,C.V4p)`）。

## 5. 事实（`Stage229_Case_Codec_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | OnRoomNotify case labels | 26 | 3,4,5,6,7,9,10,11,12,15,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35 |
| F-02 | OnRoomNotify handler methods | 18 total（17 Stage229 + OnGameStart Stage225） | 17 切片在 `restored/methods/room_notify/`；inline 15/24/25 与 no-op 21 在 Stage225 `OnRoomNotify` |
| F-03 | Inline TLV cases | 15→10007, 24→20014, 25→10060 | `OnRoomNotify` 内 `GetTLVValueByType` 调用 |
| F-04 | Handler-scanned TLV types | 10013, 10006, 10058, 10031, 10067 | OnOtherStandUp/OnMoneyChange/OnAvatarChange/OnPrivateRoomNeedReEnter |
| F-05 | SLOT_HOLD_REASON_MAP entries | 8 | 见 §3；未命中回退 `GiveCardAnim(30)` |
| F-06 | resolveHoldReason | `(c=a.SLOT_HOLD_REASON_MAP[d])!=null?c:n.n.GiveCardAnim` | 36050 `static`；由 `execute()` 调用 |
| F-07 | OtherInfo.Value default `_a` | 104 fields, 2552 chars | 含 15/24/25/35 等字段 |
| F-08 | OtherInfo.Value codecs (not sliced) | gMK=Ba 52832, kCg=Ma 68333, V4p=$a 37126 | module 65333 导出；体积过大仅记录 |
| F-09 | OnRoomNotify span | 2249 chars（Stage225） | `stage225_kit/restored/methods/producers/25143_OnRoomNotify.method.js` |
| F-10 | Stage229 restored slices | 20 slices / 6029 bytes | 17 handlers 2883B + resolveHoldReason 88B + SLOT map 506B + `_a` 2552B |

## 6. 证据等级

- **A 静态源码（本阶段新增）**：20 切片（6,029B）偏移精确、`node --check` 通过；`OnRoomNotify` 17 个处理器、`resolveHoldReason`、`SLOT_HOLD_REASON_MAP`、`_a` 均为原文切片；
  `OnRoomNotify` 主循环与 inline case 见 Stage225 `module_25143`。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。case 处理器运行触发未验证。
- **C 交叉印证**：`SLOT_HOLD_REASON_MAP` 的 `n.n.*` 均可由 Stage227 枚举解析（165/171/167/74/75），与 `resolveHoldReason` 回退 `GiveCardAnim(30)` 自洽；
  `_a` 字段覆盖 `OnRoomNotify` 处理器 TLV 名（PlayerCountNormalItemChangeInfo/UpdateTransparentInfo/RelationRoomServerInfo/NextSceneInfo 等）。
- **D 未确定**：module 65333 `Ba/Ma/$a` 的逐字段 wire tag 未展开（体积过大）；`OnRoomNotify` 各处理器实际运行效果未观测；`IsPauseMsgCrossStageGameResult=!0` 来源仍未确定。

## 7. 自测结果

`tools/test_stage229_tools.py` → `Stage229_Test_Results.json`：**9/9 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：20 个切片与源 `[start:end)`、字节长度、SHA-256 相等；总字节 6,029。
4. `restored_js_syntax_valid`：20 个 `.js` 切片 `node --check` 全部通过（method 包类；data/function 顶层）。
5. `room_notify_case_handlers_restored`：OnOtherSitdown/OnOffLine/OnRelogin 全文全等断言 + 14 个处理器关键原文断言。
6. `slot_hold_resolution_restored`：resolveHoldReason 全文全等；映射 8 项 `r.k.*`/`n.n.*` 计数与首尾/关键映射断言。
7. `value_default_restored`：`_a` 首尾文本、104 个 `:void 0` 字段、关键字段存在。
8. `case_map_and_facts_counted`：22 行 case 映射；引用文件存在（含 Stage225 路径）；F-01..F-10 值与关键 evidence。
9. `previous_stage_sentinels_unchanged`：Stage222–228 报告/索引哈希不变。

## 8. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage228 | Stage229 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 95% | 14.25% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 65% | 67% | 13.40% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 36% | 38% | 7.60% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 66.45% | — | **67.25%** |

- 说明：Stage229 把 C 提高 2 个百分点（OnRoomNotify 全 case 映射与处理器源码），D 提高 2 个百分点（room notify 通知语义、槽位暂停原因与 Value 字段结构）；
  数值为工程范围加权估算，非字节级源码恢复率或最终交付率。

## 9. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` case 处理器实际触发、`PauseForever`/`Resume` 实际时序、`Value` TLV 编解码。
2. **module 65333 `Ba/Ma/$a`**：52,832B / 68,333B / 37,126B 的逐字段 wire tag 未展开（可从 `_a` 字段表与 `Ba` 片段抽取 tag 映射作为文档，而非整函数切片）。
3. **`IsPauseMsgCrossStageGameResult=!0` 来源**：module 20939 配置之外无静态赋值（沿用 D）。
4. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
5. **归档**：本阶段产物按 Stage220–228 结构上传 GitHub（`recovery_stages/stage229/` + `analysis/stage229/` 镜像）。

## 10. 交付文件清单（scratch/stage229_kit/）

- `README.md`、`inputs/Stage229_Input_Sources.json`
- `tools/stage229_restore.py`、`tools/test_stage229_tools.py`
- `analysis/stage229/Stage229_Progress_Report.md`（本文件）
- `analysis/stage229/Stage229_Source_Index.csv`（20 行）
- `analysis/stage229/Stage229_OnRoomNotify_Case_Map.csv`（22 行）
- `analysis/stage229/Stage229_Case_Codec_Facts.csv`（10 行）
- `analysis/stage229/Stage229_Machine_Summary.json`
- `analysis/stage229/Stage229_Test_Results.json`
- `restored/methods/room_notify/`（17 个 `.method.js`）
- `restored/methods/slot_hold/36050_resolveHoldReason.method.js`
- `restored/data/36050_SLOT_HOLD_REASON_MAP.data.js`
- `restored/functions/codec/65333_Value_default__a.function.js`
