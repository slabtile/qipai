# Stage233 阶段报告：`$a`（`V4p`）OtherInfo normalizer 全量还原与 `Ma` 嵌套解码器交叉校验

## 0. 阶段范围与约束

**目标**：承接 Stage232（`Ba` 559 行完整顶层子字段、`Ma`/`Ba` 外层 104/104、5 个嵌套 inline 子消息切片 + 62 行嵌套子字段），本阶段：
1. **还原 `$a`（`V4p`）normalizer 全函数**（模块 65333，abs 3406017..3443143，37,126B，拆 2 段精确切片）；
2. 抽取 **104 字段 normalizer 表达式映射**（83 inline / 21 helper-form），并与 Stage229 还原的 `_a` 默认值 104 字段顺序逐项比对（104/104 一致）；
3. 还原 **24 个 normalizer helper 函数**（19 个 helper 形式 helper + 5 个 inline 表达式 helper，9,718B）；
4. **`Ma` 嵌套解码器递归解析并与 Stage232 的 62 行嵌套子字段表交叉校验**（62/62 一致，0 missing / 0 extra）；
5. 定位 **Stage229 OnRoomNotify 8 个 TLV 字段**在 `$a` 中的 normalizer 表达式（附关联字段 `RelationRoomInfo`），外层 tag 取 Stage230 表。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、Stage224 slice/brace helper、Stage232 嵌套子字段表、Stage229 `_a` 默认函数（只读基线）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–232 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；表为静态派生分析产物。`Ma` 交叉校验为解码器静态文本解析，未在运行时观测。

## 1. 还原方法与产物

- **`$a` 定位**：`function $a(Pe){` 起点 3406017，`match_brace` 得函数体终点 3443143（`...,Qt}`），共 37,126B；`node --check` 通过。
- **两段拆分**：扫描 `$a` 内函数体深度 1、括号深度 0 的顶层 `;`（共 261 个候选），取距中点最近的语句边界（`;` 位于 abs 3424228）：
  part1 = `[3406017, 3424229)`（18,212B：`var` 声明列表 + 第 1..48 个字段 normalizer），part2 = `[3424229, 3443143)`（18,914B：字段 49..104 + 末尾 `,Qt}`）；两段拼接 == 源切片。
- **104 字段表达式**：`Qt\.([A-Za-z0-9_$]+)=` 定位 104 个赋值；括号/字符串感知扫描至顶层 `,` 或 `;` 得表达式 `[expr_start, expr_end_exclusive)`。
  helper 形式 = `Pe.<F>!==void 0&&Pe.<F>!==null?<h>(Pe.<F>):void 0`；inline 形式 = `Pe.<F>!==void 0&&Pe.<F>!==null?(<tmp>=Pe.<F>,(<obj>=<ctor>())....:void 0`；3 个字段以对象字面量为默认（`{literal}`）。
- **helper 定位**：在模块 65333（3238879..3443236）内按 `function <name>(` 唯一定位（24/24 唯一），`match_brace` 取完整函数体。
- **`Ma` 嵌套解码器**：以 `St.<Sub>=(function(` 定位 5 个嵌套 inline 消息解码器根（3343127 / 3365118 / 3374986 / 3393446 / 3403737），
  递归下降解析 `case N:if(k!==TAG)break;` 族：singular scalar（`=R.int32()` 等）、singular bigint（`=ea(R.int64()/uint64())`）、helper message（`=en(R,R.uint32())`）、
  inline message（`=(function(...){...})(R,R.uint32())`）、repeated inline message（`.push((function(...){...})(R,R.uint32()))`）、
  repeated packed（`if(k===T1){push(...);continue}if(k===T2){let q=R.uint32()+R.pos;for(...)push(...);continue}break;`，T1=单值 tag、T2=packed tag）；
  处理 case 末位 `continue}`（无分号）；嵌套 inline message 上递归。
- **校验**：`$a` 两段拼接 == `core[3406017:3443143]` 且 `node --check` 通过；24 个 helper 逐一 `node --check` 通过；两次重跑输出字节一致；与 Stage232 嵌套表 / Stage229 `_a` 顺序 / Stage230 外层 tag 交叉比对。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| value_normalizer（`$a` 2 段） | 2 | 37,126 | 全函数，按顶层 `;` 边界拆分（18,212 + 18,914） |
| normalizer_helper（helper 形式） | 19 | 9,321 | `At B In Li Ot Se Ut We Xi bt de ht li me ne o qe ye yt` |
| inline_helper（inline 表达式 helper） | 5 | 397 | `Ct Wt An N Zn` |
| **合计** | **26** | **46,844** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage233_Source_Index.csv`） |

`$a` 切片（`restored/functions/codec/`）：

| 文件 | 偏移 [start, end) | 字节 | 覆盖 |
|---|---|---:|---|
| `65333_Value_normalizer__a.part1of2.function.js` | 3406017–3424229 | 18212 | `function $a(Pe){var ...` 声明列表 + 字段 1..48（AppointmentKey..WQFriendGameInfo） |
| `65333_Value_normalizer__a.part2of2.function.js` | 3424229–3443143 | 18914 | 字段 49..104（TeamMatchInfo..NextSceneInfo）+ `,Qt}` |

## 2. `$a` normalizer 104 字段表达式（`Stage233_Normalizer_Field_Map.csv`）

- **形式分布**：inline **83**、helper-form **21**（共 104；表达式合计 32,406 字符）。
  - inline 默认对象：80 个 `ctor()` 调用（80 个互不相同的 ctor：`Xe` CompeteBuffer、`r` TDR2PBTClientInfo、`Be` DeviceID、`pn` GameSvrIPPort、`Wt` PlayerAvatarChangeInfo、`An` ExitPlayerInfo、`N` RelationRoomServerInfo、`Zn` NextSceneInfo …）
    + 3 个对象字面量默认（`LogoutPlayerInfo` 129B、`OBMatchInfo` 119B、`RtiEventScope` 128B，`default_ctor={literal}`）。
  - helper-form：21 字段使用 **19** 个 helper（`ht`×2：`PlayerMoneyChangeInfo`/`PlayerMoneyChangeInfoForGold`；`Ut`×2：`GameMsgInfo`/`PBGameMsgInfo`；其余 17 个各 1 次）。
- **列**：order(1..104), field, form, helper, default_ctor, expr_start, expr_end_exclusive, expr_length, expr_sha256。
  `expr_start` 指向 `Pe.<Field>`（`Qt.<Field>=` 起点 = expr_start − len("Qt.<Field>=")），`core[expr_start:expr_end_exclusive]` 的 SHA-256 与表逐行一致。
- **字段顺序校验**：`$a` 的 104 个 `Qt.<Field>=` 顺序与 Stage229 还原的 `65333_Value_default__a.function.js`（`_a()` 返回对象的 104 个 `X:void 0`）**逐项一致**（104/104）。
- 样例：

| order | field | form | helper / ctor | expr_len | expr_start |
|---:|---|---|---|---:|---:|
| 1 | AppointmentKey | helper | o | 80 | 3407297 |
| 2 | CompeteBuffer | inline | Xe | 208 | 3407408 |
| 12 | PlayerMoneyChangeInfo | helper | ht | 102 | 3411063 |
| 14 | PlayerCountNormalItemChangeInfo | helper | me | 132 | 3411557 |
| 15 | PlayerAvatarChangeInfo | inline | Wt | 444 | 3411730 |
| 20 | ExitPlayerInfo | inline | An | 144 | 3412937 |
| 83 | UpdateTransparentInfo | helper | li | 102 | 3437483 |
| 87 | PlayerMoneyChangeInfoForGold | helper | ht | 123 | 3438132 |
| 88 | RelationRoomInfo | helper | ye | 87 | 3438276 |
| 91 | RelationRoomServerInfo | inline | N | 200 | 3438674 |
| 104 | NextSceneInfo | inline | Zn | 135 | 3443004 |

## 3. 24 个 normalizer helper 函数（`Stage233_Normalizer_Helpers.csv`）

`helper` 按模块 65333 内 `function <name>(` 唯一定位并整函数切片；`default_ctor` 为 helper 内 `let Qt=<ctor>()`；
`normalized_fields` 为 helper 内 `Qt.<F>=` 字段序列（对象字面量 helper 取 `return{...}` 键）；`fields_using` 为 104 字段映射表中引用该 helper 的字段（inline helper 由表达式内调用扫描得到）。

| helper | 类别 | 字节 | default_ctor | 字段数 | fields_using |
|---|---|---:|---|---:|---|
| At | helper | 231 | Ht | 4 | ClientAbility |
| B | helper | 182 | k | 3 | PrivateRoomConfigInfo |
| In | helper | 2078 | Rn | 37 | BaseGameCfgData |
| Li | helper | 912 | wi | 11 | NewGameSvrPrivateTableInfo |
| Ot | helper | 175 | Ne | 2 | ClientTransparentInfo3D |
| Se | helper | 163 | le | 2 | MatchTickKey |
| Ut | helper | 171 | pt | 2 | GameMsgInfo;PBGameMsgInfo |
| We | helper | 1131 | X | 19 | PrivateRoomConfigInfoV2 |
| Xi | helper | 94 | pi | 1 | SupportPrivateRoomConfigVersionInfo |
| bt | helper | 1945 | bn | 36 | PlayerDetailInfo |
| de | helper | 135 | Ye | 2 | OBKeyInfo |
| ht | helper | 323 | x | 5 | PlayerMoneyChangeInfo;PlayerMoneyChangeInfoForGold |
| li | helper | 486 | Cn | 5 | UpdateTransparentInfo |
| me | helper | 390 | Le | 7 | PlayerCountNormalItemChangeInfo |
| ne | helper | 155 | Ie | 2 | PrivateRoomConfigInfoPBVersion |
| o | helper | 169 | n | 2 | AppointmentKey |
| qe | helper | 175 | Zt | 2 | ClientTransparentInfo |
| ye | helper | 276 | se | 4 | RelationRoomInfo |
| yt | helper | 130 | $ | 2 | TeamSvrTransparentData |
| Ct | inline_helper | 179 | K | 3 | PlayerAvatarChangeInfo |
| Wt | inline_helper | 97 | {literal} | 4 | PlayerAvatarChangeInfo |
| An | inline_helper | 39 | {literal} | 1 | ExitPlayerInfo |
| N | inline_helper | 46 | {literal} | 2 | RelationRoomServerInfo |
| Zn | inline_helper | 36 | {literal} | 1 | NextSceneInfo |

- 例：`ht`（323B）规范 `MoneyChangeReason/MoneyChangeValue(BigInt(0) 默认)/MoneyCurValue/ServiceTag/NoNeedDiBao`；
  `me`（390B）规范 `ItemChangeReason/ItemID/ItemChangeCount/ItemCurCount/ItemValidTime/ItemSeq/IsAirDropBox`；
  `li`（486B）规范 `Uin/IsUpdateTransParentData/ClientTransparentInfo(→qe)/IsUpdateTransParentData3D/ClientTransparentInfo3D(→Ot)`（helper 嵌套 helper）；
  `ye`（276B）规范 `Type/InviteSrc/RelationRoomKey((0,C.F4) 解码)/RoomNumber`；
  `An(){return{nStandUpReason:0}}`、`Zn(){return{NextSceneID:0}}`、`N(){return{RoomNumber:"",OwnerUin:0}}`、`Wt(){return{ChangeType:0,CurAvatar:void 0,PreAvatar:void 0,CurAvatarNewSkinInfo:void 0}}` 为 inline 表达式的默认对象构造器。

## 4. OnRoomNotify 关联字段 normalizer（`Stage233_OnRoomNotify_Field_Normalizers.csv`，9 行）

Stage229 `OnRoomNotify` case 表中的 **8 个 TLV 字段**全部在 `$a` 中找到 normalizer 表达式（外层 tag 取 Stage230 `Stage230_OtherInfo_Tag_Map.csv`）：

| field | 外层 tag | field# | TLV | case | handler | normalizer | helper/ctor | expr_start | len | 所在段 |
|---|---:|---:|---|---:|---|---|---|---:|---:|---|
| ExitPlayerInfo | 162 | 20 | 10013 | 4 | OnOtherStandUp | inline | An | 3412937 | 144 | part1 |
| PlayerMoneyChangeInfo | 98 | 12 | 10006 | 11 | OnMoneyChange | helper | ht | 3411063 | 102 | part1 |
| PlayerMoneyChangeInfoForGold | 698 | 87 | 10058 | 11 | OnMoneyChange | helper | ht | 3438132 | 123 | part2 |
| PlayerCountNormalItemChangeInfo | 114 | 14 | 10007 | 15 | inline | helper | me | 3411557 | 132 | part1 |
| PlayerAvatarChangeInfo | 122 | 15 | 10031 | 23 | OnAvatarChange | inline | Wt | 3411730 | 444 | part1 |
| UpdateTransparentInfo | 666 | 83 | 20014 | 24 | inline | helper | li | 3437483 | 102 | part2 |
| RelationRoomServerInfo | 730 | 91 | 10060 | 25 | inline | inline | N | 3438674 | 200 | part2 |
| NextSceneInfo | 834 | 104 | 10067 | 35 | OnPrivateRoomNeedReEnter | inline | Zn | 3443004 | 135 | part2 |
| RelationRoomInfo | 706 | 88 | — | — | — | helper | ye | 3438276 | 87 | part2 |

- `PlayerAvatarChangeInfo`（444B inline）：默认 `Wt()`，`CurAvatar`/`PreAvatar` 嵌套用 `Ct()` 规范化（`Ct` 179B，规范 `AvatarID/AvatarType/AvatarSeqNum`），另含 `CurAvatarNewSkinInfo` 嵌套。
- `RelationRoomInfo` 为关联字段（非 Stage229 OnRoomNotify TLV），单独标注 `kind=related_relation_field`。
- 每行 `expr_start/expr_length/expr_sha256` 与 `Stage233_Normalizer_Field_Map.csv` 对应字段一致。

## 5. `Ma` 嵌套解码器交叉校验（`Stage233_Ma_Nested_Crosscheck.csv`，62 行）

- **解析对象**：5 个嵌套 inline 消息解码器根（`St.<Sub>=(function(`）：`PlayerDetailInfo.PlayerDetailTLV`（3343127）、`VirtualMatchInfo.MatchInfo`（3365118）、
  `TeamMatchInfo.TeamList`（3374986）、`ConfigCardInfo.ExtraInfo`（3393446）、`NtfSocailTeamInfoSyncInfo.SyncInfo`（3403737）。
- **比对结果**：与 Stage232 `Stage232_Nested_Subfields.csv` 按 `(path, subfield, wire_tag)` 比对 **62/62 match**，missing 0、extra 0；
  `ma_kind` 分布 `scalar=42, bigint=6, message=8, repeated_message=4, repeated_packed=2`（与 Stage232 encoding 分布完全相同）。
- **解码器 wire 明细**（`ma_detail`）：`int32=40, inline=11, int64=5, bytes=3, uint64=1, helper:en=1, uint32=1`。
  其中 `int32=40` 含 2 个 repeated_packed 的元素类型（`SkillID`、`AvatarList`）；`inline=11` = 7 个 singular inline message + 4 个 repeated inline message。
- **兼容性判定**：
  - scalar / bigint：`ma_detail` 与 Stage232 `wire_kind` 直接相等（int32/uint32/bytes/int64/uint64）；
  - repeated_packed：Stage232 `wire_kind=repeated_packed`，`ma_detail` 记元素类型 int32，`ma_alt_tag` 记单值 tag（`SkillID`: 64/66；`AvatarList`: 24/26），解码器两分支都接受；
  - message：inline 形式 ↔ `message(inline)`；helper 形式 1 行 `TransparentInfo`（tag 34）：解码器 helper **`en`** ↔ 编码器 helper **`an`**（Stage232 `wire_kind=message(an)`），按 message 族判定一致并在 `note` 标注。
- 关键行示例：`VirtualMatchInfo.MatchInfo.GameItem.GameScore`(16, bigint, int64)、`CarryScore`(72, bigint, int64)、
  `HL3DMJ3DMJPlayInfo.InitModel`(56, bigint, uint64)、`TeamPlayerInfo.Uin`(8, scalar, uint32)、
  `SocialTeamUpdateCam.TransParentData`(18, scalar, bytes)、`GameItem`(42, repeated_message, inline)、`TeamPlayerInfo`(18, repeated_message, inline)。

## 6. 事实（`Stage233_Field_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | `$a` (V4p) normalizer function restored | 37126 bytes / 2 parts | 模块 65333 abs 3406017..3443143；拆分边界 abs 3424229（顶层 `;` 3424228 之后）；node --check 通过；104 个 `Qt.<Field>` 赋值 |
| F-02 | `$a` field normalizer expressions | 104 fields (83 inline / 21 helper-form) | 表达式 32,406 字符；inline 默认 80 个不同 ctor() + 3 个对象字面量；21 helper-form 用 19 个不同 helper |
| F-03 | normalizer helper functions sliced | 24 functions / 9718 bytes | 19 helper_form + 5 inline_helper；模块 65333 内唯一定义；node --check 全过 |
| F-04 | helper-form usage | 21 helper-form fields / 19 helpers | `ht`×2、`Ut`×2；17 个 helper 各 1 次 |
| F-05 | Ma nested decoder cross-check vs Stage232 | 62 / 62 match | 0 missing / 0 extra；覆盖 inline/repeated/helper message、bigint、scalar、repeated packed |
| F-06 | Ma nested kinds | scalar=42, bigint=6, message=8, repeated_message=4, repeated_packed=2 | 与 Stage232 嵌套表 encoding 分布一致 |
| F-07 | Ma decoder wire detail | int32=40, inline=11, int64=5, bytes=3, uint64=1, helper:en=1, uint32=1 | int32 含 2 个 repeated_packed 元素；TransparentInfo 解码器 `en` ↔ 编码器 `an` |
| F-08 | OnRoomNotify TLV fields with `$a` normalizers | 8 fields | ExitPlayerInfo/PlayerMoneyChangeInfo/PlayerMoneyChangeInfoForGold/PlayerCountNormalItemChangeInfo/PlayerAvatarChangeInfo/UpdateTransparentInfo/RelationRoomServerInfo/NextSceneInfo |
| F-09 | Stage233 restored slices | 26 slices / 46844 bytes | `$a` 37,126 + 24 helpers 9,718 |
| F-10 | cross-stage closures | 104/104 field order + 62/62 Ma rows + 9/9 key fields | `$a` 字段顺序 == Stage229 `_a`（104）；Ma 62 == Stage232 62；8 个 OnRoomNotify TLV + RelationRoomInfo 外层 tag 与 Stage230 表一致 |

## 7. 证据等级

- **A 静态源码（本阶段新增）**：26 个精确切片（`$a` 2 段 37,126B + 24 helper 函数 9,718B），偏移/SHA-256 与源文件逐一对齐、`node --check` 通过；104 行字段映射、24 行 helper 表、9 行 OnRoomNotify normalizer 表、62 行 Ma 交叉表均由原文自动抽取/解析。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。`$a` normalizer 与 `Ma` 解码未运行验证。
- **C 交叉印证**：`$a` 104 字段顺序 == Stage229 `_a` 默认字段顺序；`Ma` 嵌套解码器 62 行 == Stage232 嵌套子字段 62 行（`(path, subfield, wire_tag)` 全等）；8 个 Stage229 OnRoomNotify TLV 字段均有 `$a` 表达式，外层 tag 与 Stage230 表一致；`Ma` 外层 104/104（Stage231）沿用。
- **D 未确定**：80 个 inline 默认 ctor（`Xe/r/Be/...`）与 helper 内部再调用的 ctor（`x/Le/Cn/K/Ht/...`）仅记录名称未切片；`$a` 中 3 个对象字面量默认之外的其他辅助函数（`(0,C.F4)` 等）未展开；若 `Pe` 值缺失/为 null 的默认填充语义仅按代码文本记录未运行验证；`IsPauseMsgCrossStageGameResult=!0` 仍无静态赋值；`Ma` 嵌套之外的其余外字段解码器未逐字段解析；运行时未观测。

## 8. 自测结果

`tools/test_stage233_tools.py` → `Stage233_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：26 个切片与源 `[start:end)`、字节长度、SHA-256 相等，总字节 46,844；`$a` 两段拼接 == `core[3406017:3443143]`（37,126B，`function $a(Pe){...` 至 `,Qt}`），边界 3424229。
4. `restored_js_syntax_valid`：`$a` 拼接文本 + 24 个 helper 文件 `node --check` 全部通过（25 项）。
5. `normalizer_field_map`：104 行、order 1..104、83/21 分布、逐行 `core[expr_start:expr_end_exclusive]` 的 SHA-256 一致、14 个关键字段断言、字段顺序 == Stage229 `_a` 104 字段顺序。
6. `normalizer_helpers_restored`：24 行、长度集合、源码切片/哈希一致、19/5 类别、`ht`/`Ut`/`Ct`/`Wt`/`An`/`N`/`Zn` 的 `fields_using`、关键 `normalized_field_count`、`default_ctor` 断言。
7. `ma_nested_crosscheck`：62 行全 match=yes、kind 42/6/8/4/2、detail 40/11/5/3/1/1/1、11 个关键嵌套行断言（含 SkillID alt 64、AvatarList alt 24、TransparentInfo `message(an)`）。
8. `onroomnotify_field_normalizers`：9 行（8 TLV + RelationRoomInfo）、8 个字段的外层 tag/TLV/case/handler/form/helper-or-ctor 断言、与字段映射表 expr_start/length/sha 一致、`PlayerAvatarChangeInfo` note 含 `Ct()`。
9. `facts_and_summary`：F-01..F-10 值与 summary 核对。
10. `previous_stage_sentinels_unchanged`：Stage222–232 报告/索引哈希不变（含 Stage232 report `d23a9632…`、index `306a6187…`）。

## 9. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage232 | Stage233 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 99% | 99% | 14.85% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 68% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 42% | 44% | 8.80% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 68.85% | — | **69.25%** |

- 说明：Stage233 把 D 提高 2 个百分点（`$a` normalizer 104 字段全量还原 + 24 helper 切片 + `Ma` 嵌套解码器交叉校验闭合）；数值为工程范围加权估算。

## 10. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`$a` normalizer 输出对象、`PauseForever`/`Resume` 时序。
2. **`$a` 内部 ctor 与嵌套辅助**：80 个 inline 默认 ctor（`Xe/r/Be/...`）与 helper 内 ctor（`x/Le/Cn/K/Ht/...`）仅记录名称；可择机按需切片。
3. **`Ma` 嵌套之外的解码器**：104 外字段中 93 inline 解码器的顶层子字段解析未全量对表（本轮只做 5 个嵌套根 62 行）。
4. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
5. **`IsPauseMsgCrossStageGameResult=!0`**：仍无静态赋值（沿用 D）。
6. **归档**：本阶段产物按 Stage220–232 结构上传 GitHub（`recovery_stages/stage233/` + `analysis/stage233/` 镜像）。

## 11. 交付文件清单（scratch/stage233_kit/）

- `README.md`、`inputs/Stage233_Input_Sources.json`
- `tools/stage233_restore.py`、`tools/test_stage233_tools.py`
- `analysis/stage233/Stage233_Progress_Report.md`（本文件）
- `analysis/stage233/Stage233_Source_Index.csv`（26 行）
- `analysis/stage233/Stage233_Normalizer_Field_Map.csv`（104 行）
- `analysis/stage233/Stage233_Normalizer_Helpers.csv`（24 行）
- `analysis/stage233/Stage233_OnRoomNotify_Field_Normalizers.csv`（9 行）
- `analysis/stage233/Stage233_Ma_Nested_Crosscheck.csv`（62 行）
- `analysis/stage233/Stage233_Field_Facts.csv`（10 行）
- `analysis/stage233/Stage233_Machine_Summary.json`
- `analysis/stage233/Stage233_Test_Results.json`
- `restored/functions/codec/65333_Value_normalizer__a.part1of2.function.js`、`...part2of2.function.js`
- `restored/functions/codec/65333_*Normalizer_*.function.js`（24 个 helper；含 `*Default_Wt/An/N/Zn`）
