# Stage235 阶段报告：嵌套消息编解码双表（31 根 → 192 行 ×2 侧）与 10 个嵌套 helper 还原

## 0. 阶段范围与约束

**目标**：承接 Stage232（`Ba` 559 行顶层编码子字段表 + 5 根 62 行嵌套表）、Stage233（`$a` normalizer + `Ma` 5 嵌套根 62 行）、Stage234（`Ma` 顶层解码 559 行对表 + 11 解码 helper），本阶段：
1. 取 Stage232 完整表（559 行）中 `encoding ∈ {message, repeated_message}` 的 **31 个嵌套消息根**（23 message + 8 repeated_message）；
2. **Ba 编码侧**递归展开：11 个 inline 嵌套编码体（5 个即 Stage232 嵌套表 5 根 + 6 个新增）+ 20 个 helper 编码根（13 个 encoder helper 函数）；
3. **Ma 解码侧**递归展开：12 个 inline 嵌套解码体 + 19 个 helper 解码根（12 个 decoder helper 函数）；
4. 双侧 **192 行 ×2** 按 `(path, subfield, wire_tag)` 逐行比对 **192/192 match**；Stage232 嵌套 62 行子集 **62/62**；
5. 新增 **10 个嵌套 helper 切片**（6 编码 + 4 解码，5,929B）、**5 组相邻 encoder→decoder 配对**（`Gt→Fe`、`ee→Q`、`ct→Tt`、`ae→Nt`、`Lt→i`）与嵌套 helper 配对表。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、Stage224 slice/brace helper、Stage234 正则集、Stage232 完整表/嵌套表（只读基线）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–234 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；表为静态派生分析产物。嵌套双表为静态编解码文本解析，未在运行时观测。

## 1. 还原方法与产物

- **根定位**：`Stage232_OtherInfo_Subfields_Complete.csv` 中 `encoding ∈ {message, repeated_message}` → 31 行（23 message + 8 repeated_message），作为 31 个嵌套消息根（`root = parent.subfield`）。
- **Ba 编码侧**：
  - inline 11 根：在父字段 Ba guard 段（`Pe.<Field>!==void 0&&` 之间）匹配 `M.<Sub>!==void 0&&(function(v,w=e.Writer.create()){`（单数）或 `for(let it of M.<Sub>)(function(v,w=e.Writer.create()){`（重复），`match_brace` 取函数体、尾随 `)(arg,W.uint32(TAG).fork()).ldelim()` 校验 tag。5 个为 Stage232 嵌套表来源（`PlayerDetailTLV`/`MatchInfo`/`TeamList`/`ExtraInfo`/`SyncInfo`），新增 6 个（`OpnInfo`/`RewardList`/`Ticket`/`PlayerMatchRankInfo`/`Actors`/`Members`）。
  - helper 20 根：`wire_kind = message(<enc>)` → 解析 encoder helper 函数体（签名 `function <n>(Pe,Qt=e.Writer.create())`）；`enc ∈ {u,E,Z,Oe,Et,an,tn,V}`（Stage231 已切片）+ `{D,Lt,Gt,ee,ct,ae}`（本阶段切片）。
  - 递归解析器 `parse_enc(V, W)`：7 类模式（sing_inline / rep_inline / sing_helper / rep_helper / scalar（含 `.length` 变体）/ bigint / rep_packed），嵌套 inline 体按内层 `(v2,w2)` 递归；helper 消息仅记一行不展开（与 Stage232/233 口径一致）。
- **Ma 解码侧**：扫描 104 外层字段（+12 个 helper 父字段）的 message 子字段，记录 body span / helper 名（31 条：12 inline + 19 helper）；inline 根递归解析，helper 根解析对应 decoder helper 函数体（`a,L,ce,Ke,kt,en,ft,H,Tt` + `Fe,Q,Nt,i`）；`C.si` 在模块 65333 内无定义（模块 C 命名空间）→ 未展开。
  - 递归解析器 `parse_dec`：`M1/M2/M4/M8/M9/M3/M5/M6/M6I/M6B`（沿用 Stage233/234 正则集），嵌套 inline 体递归。
- **校验**：10 个切片逐一 `node --check` 通过；两次重跑字节一致；encoder/decoder 键集 192 = 192 且 kind 逐行相同、scalar/bigint 类型逐行相等；encoder 192 行 ⊇ Stage232 嵌套 62 行。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| nested_encoder_helper | 6 | 2,398 | `D Lt Gt ee ct ae` |
| nested_decoder_helper | 4 | 3,531 | `Fe Q Nt i` |
| **合计** | **10** | **5,929** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage235_Source_Index.csv`） |

切片清单（`restored/functions/codec/`，另见 `Stage235_Nested_Helpers.csv`）：

| helper | 角色 | 偏移 [start, end) | 字节 | 配对 | 相邻 | 直接子字段 |
|---|---|---|---:|---|---|---|
| D | encoder | 3239341–3239527 | 186 | —（解码 inline） | — | TransParentDataLen;TransParentData |
| Lt | encoder | 3247824–3249188 | 1364 | i | yes | VoteSeq;VoteType;VoteAdditionalInfo;ApplyVoteUin;VoteResult;TimeoutSec |
| i | decoder | 3249188–3251558 | 2370 | Lt | yes | VoteSeq;VoteType;VoteAdditionalInfo;ApplyVoteUin;VoteResult;TimeoutSec |
| Gt | encoder | 3258267–3258391 | 124 | Fe | yes | ID;Seq |
| Fe | decoder | 3258391–3258701 | 310 | Gt | yes | ID;Seq |
| ee | encoder | 3258896–3259206 | 310 | Q | yes | IsModeTrigger;UsedCardKey;HeroCardTeamCnt;HeroCardTeams |
| Q | decoder | 3259206–3259676 | 470 | ee | yes | IsModeTrigger;UsedCardKey;HeroCardTeamCnt;HeroCardTeams |
| ct | encoder | 3260053–3260259 | 206 | Tt（Stage234 切片） | yes | AvatarID;NewSkinID;NewSkinLevel |
| ae | encoder | 3270076–3270284 | 208 | Nt | yes | AvatarID;AvatarType;AvatarSeqNum |
| Nt | decoder | 3270284–3270665 | 381 | ae | yes | AvatarID;AvatarType;AvatarSeqNum |

## 2. 31 个嵌套消息根（`Stage235_Nested_Roots.csv`）

- **形式统计**：encoder_form `inline` **11** / `helper` **20**（14 个 enc helper 名：`u E Z Oe Et an tn V` + `D Lt Gt ee ct ae` + `C.u5`）；decoder_form `inline` **12** / `helper` **19**（13 个 dec helper 名：`a L ce Ke kt en ft H Tt Q Nt i` + `C.si`）。
- **状态**：`ok` **30** / `unresolved_module_C` **1**（`RelationRoomInfo.RelationRoomKey`：编码 `C.u5`、解码 `C.si` 均属模块 C，不在模块 65333 → 0 行展开）。
- **非对称根**：`NtfUpdateCamInfo.UpdateCamInfo` 编码 helper `D`、解码 inline（2 行）；其余 helper 编码根均用配对 decoder helper。

| root | encoder | decoder | 嵌套行 | 最大深度 |
|---|---|---|---:|---:|
| PlayerDetailInfo.PaiWeiCardTeamInfo | helper:ee | helper:Q | 4 | 2 |
| PlayerDetailInfo.PlayerDetailTLV | inline | inline | 27 | 5 |
| PlayerDetailInfo.AvatarNewSkinItems | helper:ct | helper:Tt | 3 | 2 |
| PlayerAvatarChangeInfo.CurAvatar | helper:ae | helper:Nt | 3 | 2 |
| PlayerAvatarChangeInfo.PreAvatar | helper:ae | helper:Nt | 3 | 2 |
| PlayerAvatarChangeInfo.CurAvatarNewSkinInfo | helper:ct | helper:Tt | 3 | 2 |
| ViewGameMsgInfo.GameMsgInfo | helper:Et | helper:kt | 2 | 2 |
| NewGameSvrPrivateTableInfo.AppointmentKey | helper:u | helper:a | 2 | 2 |
| NewGameSvrPrivateTableInfo.PrivateRoomConfigInfo | helper:E | helper:L | 3 | 2 |
| NewGameSvrPrivateTableInfo.PrivateRoomConfigInfoV2 | helper:Z | helper:ce | 19 | 2 |
| NewGameSvrPrivateTableInfo.PrivateRoomConfigInfoPBVersion | helper:Oe | helper:Ke | 2 | 2 |
| VirtualMatchInfo.MatchInfo | inline | inline | 15 | 3 |
| VirtualMatchInfo.OpnInfo | inline | inline | 3 | 2 |
| TaoDouInfo.RewardList | inline | inline | 2 | 2 |
| MatchTicket.Ticket | inline | inline | 3 | 2 |
| MatchPersistVirtualFixRoundInfo.PlayerMatchRankInfo | inline | inline | 6 | 2 |
| TeamMatchInfo.TeamList | inline | inline | 7 | 4 |
| ConfigCardInfo.ExtraInfo | inline | inline | 10 | 2 |
| StoryInfo.Actors | inline | inline | 12 | 2 |
| HLDDZPlayerDetailInfoEx.ClientTransparentInfo3D | helper:tn | helper:ft | 2 | 2 |
| UpdateTransparentInfo.ClientTransparentInfo | helper:an | helper:en | 2 | 2 |
| UpdateTransparentInfo.ClientTransparentInfo3D | helper:tn | helper:ft | 2 | 2 |
| RelationRoomInfo.RelationRoomKey | helper:C.u5 | helper:C.si | 0 | 0 |
| SvrSocailTeamInfo.Relation | helper:V | helper:H | 4 | 2 |
| SvrSocailTeamInfo.Members | inline | inline | 7 | 2 |
| NewVoteInfo.VoteInfo | helper:Lt | helper:i | 17 | 4 |
| NotifyVoteResult.VoteInfo | helper:Lt | helper:i | 17 | 4 |
| PlayerAvatarTeamChangeInfo.PaiWeiCardTeamInfo | helper:ee | helper:Q | 4 | 2 |
| PlayerAvatarTeamChangeInfo.AvatarNewSkinItems | helper:ct | helper:Tt | 3 | 2 |
| NtfSocailTeamInfoSyncInfo.SyncInfo | inline | inline | 3 | 3 |
| NtfUpdateCamInfo.UpdateCamInfo | helper:D | inline | 2 | 2 |

（合计 192 行；最大深度 5 仅出现在 `PlayerDetailTLV` 的 `SectionScoreInfo` 3 行。）

## 3. 嵌套编码/解码子字段与交叉校验（192 行 ×2 + 192 行）

- **`Stage235_Nested_Encoder_Subfields.csv`（192 行）**：列 root, path, depth, subfield, wire_tag, field_number, wire_kind, encoding。
  depth `2=133, 3=24, 4=32, 5=3`；encoding `scalar=148, bigint=11, message=19, repeated_message=8, repeated_packed=6`；scalar 类型 `int32=103, uint32=32, bytes=11, string=2`。
- **`Stage235_Nested_Decoder_Subfields.csv`（192 行）**：列 root, path, depth, subfield, wire_tag, field_number, ma_kind, ma_detail, ma_alt_tag；kind 分布与编码侧逐项相同。
- **`Stage235_Nested_Crosscheck.csv`（192 行）**：**192/192 match**（0 missing / 0 extra / 0 kind mismatch / scalar·bigint 类型逐行相等）。
- **repeated_packed 6 行**（编码侧 `repeated_packed` ↔ 解码侧 `int32` 元素 + 单值 tag）：`HL3DMJ3DMJPlayInfo.AvatarList` 26(24)、`ExtraInfo.SkillID` 66(64)、`Actors.ItemID` 58(56)、`Actors.ItemNum` 66(64)、`Actors.HandTiles` 82(80)、`Actors.NeedTiles` 98(96)。
- **message helper 注记**：`Gt→Fe` 4 行（`PaiWeiCardTeamInfo.UsedCardKey/HeroCardTeams` ×2 字段）、`C.u5→C.si` 1 行（`SvrSocailTeamInfo.Relation.RelationRoomKey`）、`an→en` 1 行（`PlayerDetailTLV.Value.DDZPlayInfo.TransparentInfo`）；其余 21 行 message/repeated_message 为 inline↔inline。
- **depth 5 的 3 行**：`PlayerDetailInfo.PlayerDetailTLV.Value.HL3DMJ3DMJPlayInfo.SectionScoreInfo.{CurSectionScore(8),EnterSectionScore(16),ProtectSection(24)}`。
- 样例：`NewVoteInfo.VoteInfo.VoteResult.VoteResultList.Uin` 8 uint32；`VoteInfo.VoteAdditionalInfo.AddMoreRoundInPrivateRoomVoteInfo.AddMoreRoundNum` 8 int32；`NtfUpdateCamInfo.UpdateCamInfo.TransParentData` 18 bytes；`StoryInfo.Actors.ItemID` 58 repeated_packed int32。

## 4. 嵌套 helper 与配对

- **`Stage235_Nested_Helpers.csv`（10 行）**：helper, role, symbol, restored_path, start, end_exclusive, length, sha256, partner, partner_span, partner_adjacent, partner_in_stage235, direct_subfield_count, direct_subfields, used_by_roots, referenced_by, note。
  - `used_by_roots`：`ee/Q` → `PlayerDetailInfo.PaiWeiCardTeamInfo;PlayerAvatarTeamChangeInfo.PaiWeiCardTeamInfo`；`ct` → `PlayerDetailInfo.AvatarNewSkinItems;PlayerAvatarChangeInfo.CurAvatarNewSkinInfo;PlayerAvatarTeamChangeInfo.AvatarNewSkinItems`；`ae/Nt` → `PlayerAvatarChangeInfo.CurAvatar;PlayerAvatarChangeInfo.PreAvatar`；`Lt/i` → `NewVoteInfo.VoteInfo;NotifyVoteResult.VoteInfo`；`D` → `NtfUpdateCamInfo.UpdateCamInfo`。
  - `referenced_by`：`Gt`/`Fe` 各 4 条路径（`UsedCardKey`/`HeroCardTeams` ×2 字段）——它们是二级嵌套消息 helper（HeroCardTeam）。
- **`Stage235_Nested_Pair_Map.csv`（4 行，合计 27 行 = 192 行中 message/repeated_message 总数）**：

| enc_helper | dec_target | dec_form | rows | roots |
|---|---|---|---:|---|
| C.u5 | helper:C.si | helper | 1 | SvrSocailTeamInfo.Relation |
| Gt | helper:Fe | helper | 4 | PlayerAvatarTeamChangeInfo.PaiWeiCardTeamInfo;PlayerDetailInfo.PaiWeiCardTeamInfo |
| an | helper:en | helper | 1 | PlayerDetailInfo.PlayerDetailTLV |
| inline | inline | inline | 21 | （21 行 inline 消息） |

- 配对关系对 Stage234 顶层配对表的补充：新增 `Gt→Fe`；`C.u5→C.si`、`an→en` 与顶层一致；`ct→Tt` 的 Tt 在 Stage234 切片。

## 5. 事实（`Stage235_Field_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | nested message roots (Stage232 message/repeated_message rows) | 31 roots (23 message / 8 repeated_message) | encoder forms: inline 11, helper 20; decoder forms: inline 12, helper 19; helper-encoded roots use 14 enc helpers + 13 dec helpers |
| F-02 | nested encoder subfields (Ba) | 192 rows / depth 2..5 | depth: d2=133, d3=24, d4=32, d5=3; encoding: scalar=148, bigint=11, message=19, repeated_message=8, repeated_packed=6; scalar types: int32=103, uint32=32, bytes=11, string=2 |
| F-03 | nested decoder subfields (Ma) | 192 rows / depth 2..5 | kind distribution identical to encoder side |
| F-04 | nested encoder vs decoder cross-check | 192 / 192 match | 0 missing / 0 extra on (path, subfield, wire_tag); 0 kind mismatches; scalar/bigint types equal |
| F-05 | Stage232 nested 62-row table subset | 62 / 62 contained | 5 nested roots of Stage232_Nested_Subfields.csv ⊆ 192 encoder rows |
| F-06 | nested helper slices | 10 functions / 5929 bytes | 6 encoder helpers (D,Lt,Gt,ee,ct,ae) 2398B + 4 decoder helpers (i,Fe,Q,Nt) 3531B |
| F-07 | adjacent encoder->decoder pairs (Stage235 helpers) | 5 / 5 adjacent | Lt->i, Gt->Fe, ee->Q, ct->Tt, ae->Nt; D has no decoder function (inline in NtfUpdateCamInfo) |
| F-08 | nested message helper pair map | 3 pairs + inline | C.u5->helper:C.si(1); Gt->helper:Fe(4); an->helper:en(1); inline->inline(21); total 27 rows; conflicts 0 |
| F-09 | root expansion status | 30 / 31 roots expanded | unresolved: RelationRoomInfo.RelationRoomKey (module C helpers C.u5/C.si not in module 65333) |
| F-10 | cross-stage closures | 62 subset + 31 roots + 10 new slices | Stage232 nested 62 ⊂ 192; Stage234 top-level 559 unchanged; pair map extends Stage234 with Gt->Fe; encoder/decoder 192 identical keys |

## 6. 证据等级

- **A 静态源码（本阶段新增）**：10 个精确切片（5,929B），偏移/SHA-256 与源文件逐一对齐、`node --check` 通过；31 根、192 行 ×2、192 行交叉表、10 行 helper 表、4 行配对表均由原文自动解析/派生。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。嵌套编解码未运行验证。
- **C 交叉印证**：Stage232 嵌套 62 行 ⊂ 192 编码行（62/62）；Stage234 顶层 559 对表不受影响（同一批 `module 65333` 文本）；encoder/decoder 两侧 192 键与 kind 逐行一致、scalar 类型相等；5 组相邻配对（encoder 结束 == decoder 起始）；配对表双射（0 冲突）；`RelationRoomKey` 双侧同为模块 C helper（对称未展开）。
- **D 未确定**：模块 C helper `C.u5`/`C.si` 未定位（`RelationRoomKey` 根 0 行）；helper 消息子字段（Gt/Fe、Tt、en 等）在 192 行双表中只记一行未递归展开（仅 helper 表记 direct_subfields）；`$a` 内部 ctor（Stage233 D）未切片；若字段缺失/为 null 的默认语义未运行验证；`IsPauseMsgCrossStageGameResult=!0` 仍无静态赋值；运行时未观测。

## 7. 自测结果

`tools/test_stage235_tools.py` → `Stage235_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：10 个切片与源 `[start:end)`、字节长度、SHA-256 相等，总字节 5,929；symbol/起始/长度断言。
4. `restored_js_syntax_valid`：10 个函数切片 `node --check` 全部通过；encoder 签名 `(Pe,Qt=e.Writer.create())`，decoder 签名 `(Pe,Qt){let ... e.Reader`。
5. `nested_helpers_and_adjacency`：10 行 helper 表、6 enc + 4 dec、9 个 helper 相邻（含 `ct→Tt` partner 于 Stage234）、`D` 无配对、direct_subfield 计数（2/6/6/2/2/4/4/3/3/3）、direct_subfields、`used_by_roots`、`referenced_by` 4 条断言。
6. `nested_roots`：31 行、enc inline 11/helper 20、dec inline 12/helper 19、status ok 30 + unresolved 1、nested_rows 合计 192、12 个根的行数/最大深度断言、`RelationRoomKey`/`UpdateCamInfo` 形式断言。
7. `nested_encoder_subfields`：192 行、`field_number==wire_tag>>3`、depth 133/24/32/3、encoding 148/11/19/8/6、scalar 类型 103/32/11/2、8 个关键行断言、Stage232 嵌套 62 行子集断言。
8. `nested_decoder_and_crosscheck`：解码 192 行同分布、`ma_alt_tag` 断言（ItemID 56、AvatarList 24）、交叉 192 行全 match=yes、`Gt→Fe`/`C.u5→C.si`/`an→en` 注记断言、packed 注记 6 行、`single tag 56 and packed tag 58` 等。
9. `pair_map_and_facts`：4 行配对表（C.u5 1 / Gt 4 / an 1 / inline 21，合计 27）、F-01..F-10 值与 summary 核对。
10. `previous_stage_sentinels_unchanged`：Stage222–234 报告/索引哈希不变（含 Stage234 report `83fa5570…`、index `6bac48dc…`）。

## 8. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage234 | Stage235 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 99% | 99% | 14.85% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 68% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 46% | 48% | 9.60% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 69.65% | — | **70.05%** |

- 说明：Stage235 把 D 提高 2 个百分点（31 个嵌套消息根在 Ba/Ma 双侧递归展开 192 行并 192/192 对齐 + 10 个嵌套 helper 切片 + 相邻配对/配对表闭合）；数值为工程范围加权估算。

## 9. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`$a` normalizer 输出对象、`PauseForever`/`Resume` 时序。
2. **模块 C helper**：`C.u5`/`C.si`（RelationRoomKey 编解码）与 `C.F4`（normalizer）不在模块 65333，可定位其所属模块后切片。
3. **helper 消息子字段展开**：`Gt/Fe`（HeroCardTeam）、`Tt/ct`（AvatarNewSkinItem）、`en/an` 等 helper 消息在 192 行表中只记一行；如需可展开为更深一层。
4. **`$a` 内部 ctor**：80 个 inline 默认 ctor 与 helper 内 ctor 仅记录名称；可择机按需切片。
5. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
6. **`IsPauseMsgCrossStageGameResult=!0`**：仍无静态赋值（沿用 D）。
7. **归档**：本阶段产物按 Stage220–234 结构上传 GitHub（`recovery_stages/stage235/` + `analysis/stage235/` 镜像）。

## 10. 交付文件清单（scratch/stage235_kit/）

- `README.md`、`inputs/Stage235_Input_Sources.json`
- `tools/stage235_restore.py`、`tools/test_stage235_tools.py`
- `analysis/stage235/Stage235_Progress_Report.md`（本文件）
- `analysis/stage235/Stage235_Source_Index.csv`（10 行）
- `analysis/stage235/Stage235_Nested_Helpers.csv`（10 行）
- `analysis/stage235/Stage235_Nested_Roots.csv`（31 行）
- `analysis/stage235/Stage235_Nested_Encoder_Subfields.csv`（192 行）
- `analysis/stage235/Stage235_Nested_Decoder_Subfields.csv`（192 行）
- `analysis/stage235/Stage235_Nested_Crosscheck.csv`（192 行）
- `analysis/stage235/Stage235_Nested_Pair_Map.csv`（4 行）
- `analysis/stage235/Stage235_Field_Facts.csv`（10 行）
- `analysis/stage235/Stage235_Machine_Summary.json`
- `analysis/stage235/Stage235_Test_Results.json`
- `restored/functions/codec/65333_<Msg>Encoder_<h>.function.js`（6 个）与 `65333_<Msg>Decoder_<h>.function.js`（4 个）
