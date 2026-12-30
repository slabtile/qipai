# Stage230 阶段报告：OtherInfo.Value wire-tag 表 / 关键字段编码器 / 配置预设模块源码还原

## 0. 阶段范围与约束

**目标**：承接 Stage229（`OtherInfo.Value` 默认结构 `_a` 104 字段、OnRoomNotify case 处理器），本阶段补齐：
1. module 65333 `OtherInfo.Value` 外层编码 `Ba`（`gMK`，52,832B）的**字段级 wire-tag 映射表**（104 字段）与 8 个 OnRoomNotify TLV 字段的**精确编码表达式切片**；
2. `re` 金额编码器（`PlayerMoneyChangeInfo` / `PlayerMoneyChangeInfoForGold` 共用，`MoneyChangeValue/MoneyCurValue` int64 越界检查）；
3. module 20939 配置预设模块整体切片（`Kv`/`mV`；`IsPauseMsgCrossStageGameResult=!1` 三处上下文的宿主模块）。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、基线 wxapkg 哈希与 Stage229 `_a` 字段表（用于对齐校验）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–229 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；`Ba` 的 8 个字段表达式为 `Ba` 函数体内的精确子串（不是独立函数）。语义说明为静态分析注记。

## 1. 还原方法与产物

- module 20939：用 `module_index` 的模块区间 `(1245505, 1257894)` 整体切片。
- `re`：`span_brace(core, 3264158, "function re(")` 取函数体并校验等于 `(3264158, 3264878)`。
- 字段表达式：在 `Ba` 区间 `[3284810, 3337642)` 内按 `Pe\.([A-Za-z0-9_$]+)!==void 0&&` 守卫（104 个）切分语句；对 8 个目标字段取「从 `Pe.<Field>!==void 0&&` 到首个子句 `.ldelim()`」（去尾部 `,` 或 `,Qt}`），
  与硬编码 `(start, end)` 逐一 `assert` 相等；全部以 `.ldelim()` 结尾。
- 派生表：`parse_tag_map` 对每个守卫取首个 `Qt.uint32(N)` 得外层 wire tag（`field_number = N>>3`、`wire_type = N&7`、`inline`/`helper:<fn>`）；
  `build_subfield_rows` 在 8 个片段内以 `M.<Sub>!==...&&Qe.uint32(N)`（scalar）与 `M.<Sub>!==void 0&&<helper>(M.<Sub>,Qe.uint32(N).fork()).ldelim()`（message）抽子字段 tag，`re` 的 5 个子字段显式列出。
- 校验：10 个 `.js` 切片逐一 `node --check` 通过（module 包入 `const __M = {...};`；其余顶层表达式/函数原样）；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| module | 1 | 12,393 | module 20939 配置预设（`We` 发牌批次 + `Ie` 静态预设 3 组） |
| function | 1 | 720 | `re` 金额编码器（65333） |
| field_encoder（`Ba` 子串） | 8 | 2,280 | 8 个 OnRoomNotify TLV 字段的外层编码表达式 |
| **合计** | **10** | **15,393** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage230_Source_Index.csv`） |

切片清单：

| module | 符号 | 类别 | 偏移 [start, end) | 字节 | 备注 |
|---|---|---|---|---:|---|
| 20939 | `module_20939_GameConfigPresets` | module | 1245505–1257894 | 12393 | `Kv:()=>Ie, mV:()=>We`；`class We` 发牌批次；`class Ie` 静态预设；3× `IsPauseMsgCrossStageGameResult=!1`（rel 2493/7200/9416 → abs 1248001/1252708/1254924）；483 个 `=` |
| 65333 | `re` | function | 3264158–3264878 | 720 | MoneyChange 编码器：`MoneyChangeReason(8)`、`MoneyChangeValue(16 int64)`、`MoneyCurValue(24 int64)`、`ServiceTag(32)`、`NoNeedDiBao(40)` |
| 65333 | `PlayerCountNormalItemChangeInfo` | field_encoder | 3294749–3295291 | 542 | 外层 tag 114；case 15 / TLV 10007 |
| 65333 | `UpdateTransparentInfo` | field_encoder | 3330726–3331249 | 523 | 外层 tag 666；case 24 / TLV 20014 |
| 65333 | `RelationRoomServerInfo` | field_encoder | 3332853–3333095 | 242 | 外层 tag 730；case 25 / TLV 10060 |
| 65333 | `NextSceneInfo` | field_encoder | 3337464–3337638 | 174 | 外层 tag 834；case 35 / TLV 10067 |
| 65333 | `PlayerAvatarChangeInfo` | field_encoder | 3295292–3295708 | 416 | 外层 tag 122；case 23 / TLV 10031 |
| 65333 | `ExitPlayerInfo` | field_encoder | 3299458–3299640 | 182 | 外层 tag 162；case 4 / TLV 10013 |
| 65333 | `PlayerMoneyChangeInfo` | field_encoder | 3294262–3294355 | 93 | 外层 tag 98；case 11 / TLV 10006；`re(Pe.PlayerMoneyChangeInfo,Qt.uint32(98).fork()).ldelim()` |
| 65333 | `PlayerMoneyChangeInfoForGold` | field_encoder | 3331826–3331934 | 108 | 外层 tag 698；case 11 / TLV 10058；`re(Pe.PlayerMoneyChangeInfoForGold,Qt.uint32(698).fork()).ldelim()` |

## 2. OtherInfo.Value 外层 wire-tag 表（104 字段）

`Stage230_OtherInfo_Tag_Map.csv`（104 行，按 `Ba` 声明顺序；字段集合与顺序与 Stage229 `_a` 完全一致）：

- tag 自 **10** 起以 8 递增至 **834**（字段号 1..104；wire_type 恒为 2，length-delimited）；严格单调递增。
- **inline 93 个 + helper 11 个**：helper 函数（`Ba` 内局部函数）映射字段：
  `u`→AppointmentKey(10)、`E`→PrivateRoomConfigInfo(58)、`Z`→PrivateRoomConfigInfoV2(66)、`re`→PlayerMoneyChangeInfo(98)/PlayerMoneyChangeInfoForGold(698)、
  `Et`→GameMsgInfo(130)/PBGameMsgInfo(450)、`an`→ClientTransparentInfo(282)、`tn`→ClientTransparentInfo3D(650)、`V`→RelationRoomInfo(706)、`Oe`→PrivateRoomConfigInfoPBVersion(778)。
- 与 OnRoomNotify 相关的 8 个字段：`PlayerMoneyChangeInfo=98`、`PlayerCountNormalItemChangeInfo=114`、`PlayerAvatarChangeInfo=122`、`ExitPlayerInfo=162`、
  `UpdateTransparentInfo=666`、`PlayerMoneyChangeInfoForGold=698`、`RelationRoomServerInfo=730`、`NextSceneInfo=834`。
- 其余 96 个字段（如 `PlayerDetailInfo=74`、`LockInfo=138`、`BaseGameCfgData=146`、`PlayerGameID`、`SvrSocailTeamInfo=754` 等）tag 均在 CSV 中逐行给出。

## 3. 子字段 tag 表（25 行，8 个字段）

`Stage230_OtherInfo_Subfield_Tags.csv`：

| parent | 子字段（wire_tag，wire_kind） |
|---|---|
| PlayerCountNormalItemChangeInfo | ItemChangeReason(8 int32)、ItemID(16 int32)、ItemChangeCount(24 int32)、ItemCurCount(32 int32)、ItemValidTime(40 int32)、ItemSeq(48 int32)、IsAirDropBox(56 int32) |
| UpdateTransparentInfo | Uin(8 uint32)、IsUpdateTransParentData(16 int32)、ClientTransparentInfo(26 message→`an`)、IsUpdateTransParentData3D(32 int32)、ClientTransparentInfo3D(42 message→`tn`) |
| RelationRoomServerInfo | RoomNumber(10 string)、OwnerUin(16 uint32) |
| NextSceneInfo | NextSceneID(8 int32) |
| PlayerAvatarChangeInfo | ChangeType(8 int32)、CurAvatar(18 message→`ae`)、PreAvatar(26 message→`ae`)、CurAvatarNewSkinInfo(34 message→`ct`) |
| ExitPlayerInfo | nStandUpReason(8 int32) |
| PlayerMoneyChangeInfo/ForGold(via re) | MoneyChangeReason(8 int32)、MoneyChangeValue(16 int64)、MoneyCurValue(24 int64)、ServiceTag(32 int32)、NoNeedDiBao(40 uint32) |

- 对照 Stage229 处理器：`OnOtherStandUp` 读 `ExitPlayerInfo.nStandUpReason`（tag 8）；`OnAvatarChange` 读 `CurAvatar.AvatarID/AvatarSeqNum`、`PreAvatar.AvatarID`、`CurAvatarNewSkinInfo`；`OnPrivateRoomNeedReEnter` 读 `NextSceneInfo.NextSceneID`；
  `OnRoomNotify` case 15 读 `ItemID/ItemSeq/ItemCurCount/ItemValidTime`；`OnMoneyChange`/`SendMoneyChangeMsg` 读 `MoneyChangeReason/MoneyChangeValue/MoneyCurValue/ServiceTag`；`OnOtherSitdown`/`OnPrivateRoomRenew` 走 `DispatchTLVFromGameSvr`（Stage225 `module_25143` 已还原）。
- `re` 对 `MoneyChangeValue`/`MoneyCurValue` 做 `BigInt.asIntN(64, v) !== v` 越界抛错（`value provided for field message.MoneyChangeValue of type int64 too large` 等），并用 `.int64(toString())` 写入。

## 4. module 20939 配置预设（`IsPauseMsgCrossStageGameResult` 宿主）

- 导出：`t.d(be,{Kv:()=>Ie,mV:()=>We})`。`class We`（发牌批次配置：`PlayerNum/CardNumPerDeal/MaxDealCount/CenterOffset`，`IsStartOfBatch(k)`）；
  `class Ie`（静态配置预设：`static Reset()` + 3 组预设，483 个 `=` 赋值）。
- 三处 `IsPauseMsgCrossStageGameResult=!1`：模块内相对偏移 2493 / 7200 / 9416（绝对 1248001 / 1252708 / 1254924；前两处在 `ce.*` 预设、第三处在 `Ie.*` 预设），本模块与 core 全量均无 `=!0`（F-08：0 处）。
  Stage227 D 项“置位来源”维持未确定：静态上该开关恒为 false。
- 与本阶段相关的配置项（如 `IsShowReconnectTips=!1` 等）也在同一模块内，后续玩家可通过本切片直接查询任意预设字段默认值。

## 5. 事实（`Stage230_Field_Codec_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | OtherInfo outer fields | 104 | `Ba` 的 `Pe.<Field>!==void 0&&` 守卫数 = 104 = Stage229 `_a` 字段数 |
| F-02 | outer tag range | 10..834（field 1..104） | 严格单调递增；wire_type 全为 2 |
| F-03 | encoding styles | inline=93, helper=11 | helper：`E, Et, Oe, V, Z, an, re, tn, u` |
| F-04 | OnRoomNotify 8 fields outer tags | 114/666/730/834/122/162/98/698 | PlayerCountNormalItemChangeInfo/UpdateTransparentInfo/RelationRoomServerInfo/NextSceneInfo/PlayerAvatarChangeInfo/ExitPlayerInfo/PlayerMoneyChangeInfo/PlayerMoneyChangeInfoForGold |
| F-05 | sub-fields extracted | 25 | 7+5+2+1+4+1+5 |
| F-06 | MoneyChange int64 handling | `MoneyChangeValue(16)/MoneyCurValue(24)` int64 via `BigInt.asIntN(64)` 范围检查 | `re` 越界抛错 + `.int64(toString())` |
| F-07 | module 20939 config presets | 12389 chars / 12393 bytes | `Kv:()=>Ie, mV:()=>We`；`IsPauseMsgCrossStageGameResult=!1` 位于 1248001/1252708/1254924 |
| F-08 | IsPauseMsgCrossStageGameResult true-assignment | 0 in core | 3 处均 `=!1`；47 包单文件扫描无 `=!0` |
| F-09 | Ba/Ma/$a still unsliced | Ba 52832 / Ma 68333 / $a 37126 chars | 本阶段仅切 8 个外层字段表达式与 `re`；整函数仍为事实记录 |
| F-10 | Stage230 restored slices | 10 slices / 15393 bytes | module 20939 + re(720B) + 8 field encoders |

## 6. 证据等级

- **A 静态源码（本阶段新增）**：10 切片（15,393B）偏移精确、`node --check` 通过；外层 tag 表 104 行由原文守卫自动抽取并与 Stage229 `_a` 对齐；子字段 tag 25 行由片段自动抽取。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。TLV 实际解码/编码未运行验证。
- **C 交叉印证**：8 个外层 tag 对应 Stage229 OnRoomNotify 的 8 个 TLV 字段（10007/20014/10060/10067/10031/10013/10006/10058），子字段名与处理器读取的字段名完全一致；
  `re` 被 `PlayerMoneyChangeInfo`(98) 与 `ForGold`(698) 两处 helper 调用引用；`a.SLOT_HOLD_REASON_MAP`/`_a`（Stage229）字段集合与 `Ba` 守卫集合一致（104）。
- **D 未确定**：`Ba`/`Ma`/`$a` 完整函数体（52,832 / 68,333 / 37,126 chars）未整切片，其余 96 个字段仅给出外层 tag（子字段未逐一抽取）；
  `IsPauseMsgCrossStageGameResult=!0` 仍无静态赋值；运行时编解码/派发未观测。

## 7. 自测结果

`tools/test_stage230_tools.py` → `Stage230_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：10 个切片与源 `[start:end)`、字节长度、SHA-256 相等；总字节 15,393。
4. `restored_js_syntax_valid`：10 个 `.js` 切片 `node --check` 全部通过（module 包对象；其余顶层）。
5. `module_20939_presets_restored`：首尾文本、字节 12,393、3× `IsPauseMsgCrossStageGameResult=!1`、无 `=!0`、483 个 `=`。
6. `money_change_encoder_restored`：`re` 长 720、两处 `BigInt.asIntN(64,`、两条越界错误消息、5 个 `.int64/.int32/.uint32` 子句。
7. `field_encoders_restored`：8 个文件长度/前缀/结尾 tag 逐一断言 + 各字段子句原文断言。
8. `outer_tag_map_matches_value_default_fields`：104 行、tag 严格递增、全 wire_type 2、首尾 10/834、字段号 1..104、关键 tag、encoding 计数 93/11、与 Stage229 `_a` 字段集合与顺序一致。
9. `subfield_tags_and_facts_counted`：25 行、关键子字段（含 message helper 与 `re` int64）、F-01..F-10 值与关键 evidence。
10. `previous_stage_sentinels_unchanged`：Stage222–229 报告/索引哈希不变。

## 8. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage229 | Stage230 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 95% | 96% | 14.40% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 67% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 38% | 40% | 8.00% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 67.25% | — | **68.00%** |

- 说明：Stage230 把 A 提高 1 个百分点（OtherInfo.Value 外层 104 字段 wire-tag 全表 + 8 字段子字段 tag），C 提高 1 个百分点，D 提高 2 个百分点（TLV 字段级语义与配置预设默认值）；
  数值为工程范围加权估算，非字节级源码恢复率或最终交付率。

## 9. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`PauseForever`/`Resume` 时序、`Value` 编解码。
2. **`Ba/Ma/$a` 其余字段**：其余 96 个字段的子字段 tag 可从 `Ba` 同法批量抽取（本阶段只做了 8 个 OnRoomNotify 字段 + `re`）。
3. **`IsPauseMsgCrossStageGameResult=!0` 来源**：module 20939 预设内均为 `=!1`，无静态 `=!0`（沿用 D）。
4. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
5. **归档**：本阶段产物按 Stage220–229 结构上传 GitHub（`recovery_stages/stage230/` + `analysis/stage230/` 镜像）。

## 10. 交付文件清单（scratch/stage230_kit/）

- `README.md`、`inputs/Stage230_Input_Sources.json`
- `tools/stage230_restore.py`、`tools/test_stage230_tools.py`
- `analysis/stage230/Stage230_Progress_Report.md`（本文件）
- `analysis/stage230/Stage230_Source_Index.csv`（10 行）
- `analysis/stage230/Stage230_OtherInfo_Tag_Map.csv`（104 行）
- `analysis/stage230/Stage230_OtherInfo_Subfield_Tags.csv`（25 行）
- `analysis/stage230/Stage230_Field_Codec_Facts.csv`（10 行）
- `analysis/stage230/Stage230_Machine_Summary.json`
- `analysis/stage230/Stage230_Test_Results.json`
- `restored/modules/module_20939_GameConfigPresets.module.js`
- `restored/functions/codec/65333_MoneyChangeEncoder_re.function.js`
- `restored/data/otherinfo_fields/`（8 个 `.data.js`）
