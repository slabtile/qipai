# Stage234 阶段报告：`Ma` 全量顶层解码器子字段对表（104 字段 / 559 行）与解码器 helper 还原

## 0. 阶段范围与约束

**目标**：承接 Stage232（`Ba` 559 行完整顶层编码子字段表）与 Stage233（`$a` normalizer 全量还原 + `Ma` 5 个嵌套根 62 行交叉校验），本阶段：
1. **解析 `Ma`（`OtherInfo.Value` 解码器，模块 65333，abs 3337642..3405975）全部 104 个外层字段解码器**，抽取顶层子字段 **559 行**；
2. 与 Stage232 `Stage232_OtherInfo_Subfields_Complete.csv` 按 `(parent, subfield, wire_tag)` 全量比对：**559/559 match**（0 missing / 0 extra / 0 mismatch）；
3. 还原 **11 个解码器 helper 函数**（10 个 field decoder + 1 个 message helper `Tt`，6,223B），验证 **10 个 encoder→decoder 相邻配对**（encoder 结束偏移 == decoder 起始偏移）；
4. 派生 message/repeated_message 子字段的 **encoder helper → decoder helper 配对表**（14 对 + inline，覆盖全部 31 行，0 冲突）；
5. 扩展 **5 类解码器模式**（8 行），闭合 Stage233 正则未覆盖的变体。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、Stage224 slice/brace helper、Stage233 正则集、Stage232 完整子字段表（只读基线）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–233 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；表为静态派生分析产物。`Ma` 解析为解码器静态文本解析，未在运行时观测。

## 1. 还原方法与产物

- **`Ma` 外层解码器定位**：`case N:if(mn!==TAG)break;gn.<Field>=`（`OUTER_RE`）在 `Ma` 内命中 104 个，与 Stage231 外层表 104/104 对应；
  其后随 `(function(R,L){...})(M,M.uint32())` 为 **92 个内联 IIFE 解码器**，或 `<helper>(M,M.uint32())` 为 **12 个 helper 解码字段**。
- **helper 解码字段**：按 `function <name>(Pe,Qt){let ... e.Reader` 签名在模块 65333 内唯一定位解码器 helper（10 个：`a L ce Ke en ft J H _e kt`），
  解析其函数体内 `switch(k>>>3){case N:...}` 得子字段；`J` 服务 2 个字段（`PlayerMoneyChangeInfo`/`PlayerMoneyChangeInfoForGold`），`kt` 服务 2 个字段（`GameMsgInfo`/`PBGameMsgInfo`）。
  **非对称**：`SvrSocailTeamInfo` 在 `Ba` 为 inline 编码（Stage232 `parent_encoding=inline`），在 `Ma` 由 helper `_e` 解码（10 行，单独标注）。
- **顶层子字段解析**：沿用 Stage233 的递归下降解析器（`RE_SING/RE_REP` + `RE_M1..RE_M6`），**不递归嵌套 inline 消息体**（嵌套消息记 1 行 `message(inline)`/`repeated_message` 并跳过其函数体）；
  Stage234 新增 5 个正则：
  - `repeated_helper_message`：`if(k!==TAG)break;<v>.<F>.push(Tt(R,R.uint32()));continue`（拷贝型 helper 重复消息，2 行）；
  - `repeated_packed_int32_end`：`if(k===T1){push(R.int32())...}if(k===T2){let q=R.uint32()+R.pos;for(...)push(R.int32());continue}}`（switch 末尾无 `break;`，2 行）；
  - `repeated_packed_bigint`：`push(ea(R.int64()))` 双分支（`break;` 或 `}}` 两种结尾，2 行）；
  - `repeated_packed_single_field`：单字段消息无 switch，`if(E>>>3==N){if(E===T1){...}if(E===T2){...packed...}}`（1 行：`GameScore`）；
  - `qualified_helper_message`：`<v>.<F>=(0,C.si)(R,R.uint32());continue;`（模块限定 helper 消息，1 行：`RelationRoomKey`）。
- **配对派生**：对 `message/repeated_message` 子字段行，按 `(parent, subfield, wire_tag)` 匹配后读取 `stage232 wire_kind=message(<enc>)` 与 `ma_detail=helper:<dec>`（或 `inline`）得到 enc→dec 配对；断言 enc→dec 与 dec→enc 均唯一（0 冲突）。
- **校验**：11 个切片逐一 `node --check` 通过；两次重跑字节一致；559 行对表 0 mismatch；10 个 encoder→decoder 相邻断言。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| decoder_helper（field_decoder） | 10 | 5,842 | `a L ce Ke en ft J H _e kt`（解码 12 个字段） |
| decoder_helper（message_helper） | 1 | 381 | `Tt`（AvatarNewSkinItem 消息解码器） |
| **合计** | **11** | **6,223** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage234_Source_Index.csv`） |

切片清单（`restored/functions/codec/`）：

| helper | 文件 | 偏移 [start, end) | 字节 | encoder helper（区间） | 相邻 | 子字段数 | 字段 |
|---|---|---|---:|---|---|---:|---|
| a | `65333_AppointmentKeyDecoder_a.function.js` | 3240440–3240774 | 334 | u (3240258–3240440) | yes | 2 | AppointmentKey |
| L | `65333_PrivateRoomConfigInfoDecoder_L.function.js` | 3241937–3242321 | 384 | E (3241724–3241937) | yes | 3 | PrivateRoomConfigInfo |
| ce | `65333_PrivateRoomConfigInfoV2Decoder_ce.function.js` | 3244161–3245576 | 1415 | Z (3242879–3244161) | yes | 19 | PrivateRoomConfigInfoV2 |
| Ke | `65333_PrivateRoomConfigInfoPBVersionDecoder_Ke.function.js` | 3246941–3247269 | 328 | Oe (3246774–3246941) | yes | 2 | PrivateRoomConfigInfoPBVersion |
| en | `65333_ClientTransparentInfoDecoder_en.function.js` | 3253884–3254222 | 338 | an (3253697–3253884) | yes | 2 | ClientTransparentInfo（+ 嵌套 TransparentInfo 消息 helper） |
| ft | `65333_ClientTransparentInfo3DDecoder_ft.function.js` | 3254703–3255041 | 338 | tn (3254516–3254703) | yes | 2 | ClientTransparentInfo3D |
| Tt | `65333_AvatarNewSkinItemDecoder_Tt.function.js` | 3260259–3260640 | 381 | ct (3260053–3260259) | yes | 3 | （message_helper，非顶层字段） |
| J | `65333_PlayerMoneyChangeInfoDecoder_J.function.js` | 3264878–3265398 | 520 | re (3264158–3264878) | yes | 5 | PlayerMoneyChangeInfo;PlayerMoneyChangeInfoForGold |
| H | `65333_RelationRoomInfoDecoder_H.function.js` | 3267000–3267449 | 449 | V (3266719–3267000) | yes | 4 | RelationRoomInfo（+ 嵌套 Relation 消息 helper） |
| _e | `65333_SvrSocailTeamInfoDecoder__e.function.js` | 3267986–3269386 | 1400 | —（Ba inline） | — | 10 | SvrSocailTeamInfo |
| kt | `65333_GameMsgInfoDecoder_kt.function.js` | 3271199–3271535 | 336 | Et (3271016–3271199) | yes | 2 | GameMsgInfo;PBGameMsgInfo |

## 2. `Ma` 顶层子字段 559 行（`Stage234_Ma_Decoder_Subfields.csv`）

- **行数**：559 行 / 104 个 parent 字段；`parent_decoder`：`inline` 92 字段、`helper:<name>` 12 字段。
- **kind 分布**：`scalar=494, bigint=27, message=23, repeated_message=8, repeated_packed=7`。
- **decoder_pattern 分布**（11 类）：`scalar=494, bigint=27, helper_message=16, inline_message=6, inline_repeated_message=6, repeated_packed_int32=2, repeated_helper_message=2, repeated_packed_bigint=2, repeated_packed_int32_end=2, repeated_packed_single_field=1, qualified_helper_message=1`。
- **列**：parent, parent_decoder, subfield, wire_tag, field_number, ma_kind, ma_detail, ma_alt_tag, decoder_pattern。
- 样例：

| parent | parent_decoder | subfield | tag | ma_kind | ma_detail | alt | pattern |
|---|---|---|---:|---|---|---|---|
| AppointmentKey | helper:a | AppointmentKey | 18 | scalar | bytes | | scalar |
| ConfigCardInfo | inline | ExtraInfo | 18 | message | inline | | inline_message |
| GameScoreValue | inline | GameScore | 10 | repeated_packed | int64 | 8 | repeated_packed_single_field |
| RelationRoomInfo | helper:H | RelationRoomKey | 26 | message | helper:C.si | | qualified_helper_message |
| PlayerDetailInfo | inline | AvatarNewSkinItems | 290 | repeated_message | helper:Tt | | repeated_helper_message |
| PVEStartParam | inline | AdditionItem | 18 | repeated_packed | int32 | 16 | repeated_packed_int32_end |
| PrivateTableInfo | inline | PlayerScoreInfo | 90 | repeated_packed | int64 | 88 | repeated_packed_bigint |
| SvrSocailTeamInfo | helper:_e | TeamType | 8 | scalar | int32 | | scalar |

## 3. 与 Stage232 559 行交叉校验（`Stage234_Ma_Decoder_Crosscheck.csv`）

- **结果**：**559/559 match**，missing 0、extra 0（键 `(parent, subfield, wire_tag)`）；`ma_kind` 与 Stage232 `encoding` 分布逐项相同。
- **兼容判定**：
  - `scalar` / `bigint`：`ma_detail` 与 Stage232 `wire_kind` 直接相等（int32/uint32/bytes/string/float/int64/uint64）；
  - `repeated_packed`：Stage232 `wire_kind=repeated_packed`；`ma_detail` 记元素类型、`ma_alt_tag` 记单值 tag：`AvatarSkillID` 152/154、`GameScore` 8/10、`PlayerScoreInfo` 88/90、`MoneyInBox` 16/18、`AdditionItem`/`RankItem`/`PlayerCnt` 16/18（7 行）；
  - `message` / `repeated_message`：inline ↔ `message(inline)`（11 行）；helper 行经配对表（第 4 节）判定：
    `ct→Tt` 3 行（`AvatarNewSkinItems` ×2 + `CurAvatarNewSkinInfo`）、`ee→Q` 2 行（`PaiWeiCardTeamInfo` ×2）、`ae→Nt` 2 行（`CurAvatar`/`PreAvatar`）、
    `Lt→i` 2 行（`VoteInfo` ×2）、`tn→ft` 2 行、其余 `an→en`、`Et→kt`、`u→a`、`E→L`、`Z→ce`、`Oe→Ke`、`V→H`、`C.u5→C.si` 各 1 行、`D→inline` 1 行（`NtfUpdateCamInfo.UpdateCamInfo`：encoder helper D / decoder inline，note 标注）。
  - `SvrSocailTeamInfo` 的 10 行：`Ba parent inline / Ma parent decoder helper:_e` 标注（其中 `Relation` 行同时标注 `encoder helper V -> decoder helper H`）。
- **note 覆盖**：helper 配对注记 20 行（含 1 行与 `_e` 标注合并）、repeated_packed 7 行、`_e` 非对称 10 行（含 1 行合并）、其余行空。

## 4. 解码器 helper 与 encoder↔decoder 配对

- **10 个 encoder→decoder 相邻配对（`Stage234_Decoder_Helpers.csv`）**：encoder 结束偏移 == decoder 起始偏移：
  `u→a`、`E→L`、`Z→ce`、`Oe→Ke`、`an→en`、`tn→ft`、`ct→Tt`、`re→J`、`V→H`、`Et→kt`（10/10 adjacent）。
  典型链：`ct`(3260053–3260259) → `Tt`(3260259–3260640) → `ln`(3260640–3260818，Stage233 normalizer helper)。
- **message 子字段配对表（`Stage234_Helper_Pair_Map.csv`，15 行，合计 31 行 = Stage232 message/repeated_message 子字段总数）**：

| enc_helper | dec_target | dec_form | rows | fields |
|---|---|---|---:|---|
| C.u5 | helper:C.si | helper | 1 | RelationRoomInfo |
| D | inline | inline | 1 | NtfUpdateCamInfo |
| E | helper:L | helper | 1 | NewGameSvrPrivateTableInfo |
| Et | helper:kt | helper | 1 | ViewGameMsgInfo |
| Lt | helper:i | helper | 2 | NewVoteInfo;NotifyVoteResult |
| Oe | helper:Ke | helper | 1 | NewGameSvrPrivateTableInfo |
| V | helper:H | helper | 1 | SvrSocailTeamInfo |
| Z | helper:ce | helper | 1 | NewGameSvrPrivateTableInfo |
| ae | helper:Nt | helper | 2 | PlayerAvatarChangeInfo |
| an | helper:en | helper | 1 | UpdateTransparentInfo |
| ct | helper:Tt | helper | 3 | PlayerAvatarChangeInfo;PlayerAvatarTeamChangeInfo;PlayerDetailInfo |
| ee | helper:Q | helper | 2 | PlayerAvatarTeamChangeInfo;PlayerDetailInfo |
| tn | helper:ft | helper | 2 | HLDDZPlayerDetailInfoEx;UpdateTransparentInfo |
| u | helper:a | helper | 1 | NewGameSvrPrivateTableInfo |
| inline | inline | inline | 11 | （11 个 inline 消息子字段） |

- 配对表与 `Decoder_Helpers.csv` 的 parent 级配对互补：parent 级（`re→J` 等）用于解码 12 个字段；子字段级（上表）用于 31 行 message 子字段。
- 未切片的 message decoder helper：`Q`（PaiWeiCardTeamInfo）、`Nt`（Avatar）、`i`（VoteInfo）、`C.si`（模块 C 的 RelationRoomKey 解码器）——仅派生配对，未切片（见 D）。

## 5. 事实（`Stage234_Field_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | Ma top-level decoder rows (104 outer fields) | 559 rows / 104 fields | 92 inline IIFE parent + 12 helper-decoded（10 decoder helpers: a,L,ce,Ke,en,ft,J,H,_e,kt） |
| F-02 | Ma vs Stage232 complete subfield cross-check | 559 / 559 match | 0 missing / 0 extra，mismatches 0 |
| F-03 | Ma top-level kind distribution | scalar=494, bigint=27, message=23, repeated_message=8, repeated_packed=7 | 与 Stage232 encoding 分布一致 |
| F-04 | decoder helper slices | 11 functions / 6223 bytes | 10 field decoder helpers + 1 message helper Tt；模块 65333 唯一定义 |
| F-05 | adjacent encoder->decoder helper pairs | 10 / 10 adjacent | encoder end == decoder start：u->a, E->L, Z->ce, Oe->Ke, an->en, tn->ft, ct->Tt, re->J, V->H, Et->kt |
| F-06 | message helper pair map (enc -> dec) | 14 pairs + inline | C.u5->C.si(1), D->inline(1), E->L(1), Et->kt(1), Lt->i(2), Oe->Ke(1), V->H(1), Z->ce(1), ae->Nt(2), an->en(1), ct->Tt(3), ee->Q(2), tn->ft(2), u->a(1); inline(11) |
| F-07 | Stage234-extended decoder patterns | 8 rows | repeated_helper_message=2, repeated_packed_int32_end=2, repeated_packed_bigint=2, repeated_packed_single_field=1, qualified_helper_message=1 |
| F-08 | decoder pattern distribution | scalar=494, bigint=27, helper_message=16, inline_message=6, inline_repeated_message=6, repeated_packed_int32=2, repeated_helper_message=2, repeated_packed_bigint=2, repeated_packed_int32_end=2, repeated_packed_single_field=1, qualified_helper_message=1 | 全部 559 行 |
| F-09 | parent decoder asymmetry | SvrSocailTeamInfo inline(Ba) / helper:_e(Ma) | 其余 helper 编码字段均用配对 helper 解码 |
| F-10 | cross-stage closures | 104/104 outer + 559/559 top-level rows | Stage231 外层 104/104；Stage232 559 == Ma 559；Stage233 嵌套 62 行为其中 5 个嵌套根的子集 |

## 6. 证据等级

- **A 静态源码（本阶段新增）**：11 个精确切片（6,223B），偏移/SHA-256 与源文件逐一对齐、`node --check` 通过；559 行顶层解码子字段、559 行交叉表、11 行 helper 表、15 行配对表均由原文自动解析/派生。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。`Ma` 解码未运行验证。
- **C 交叉印证**：Stage231 外层 104/104；Stage232 完整表 559 == Ma 顶层 559（`(parent, subfield, wire_tag)` 全等、kind 分布相同）；Stage233 嵌套 62 行是这 559 行中 5 个嵌套根的子集；10 个 encoder→decoder helper 在模块 65333 中首尾相邻；enc↔dec 配对双射（0 冲突）。
- **D 未确定**：message decoder helper `Q`/`Nt`/`i`/`C.si` 仅派生配对未切片（未解析其子字段）；嵌套消息解码器（inline / helper）的子字段未在本轮展开（Stage233 只做了 5 个嵌套根 62 行）；`$a` 内部 ctor（Stage233 D）未切片；若字段缺失/为 null 的解码默认值未运行验证；`IsPauseMsgCrossStageGameResult=!0` 仍无静态赋值；运行时未观测。

## 7. 自测结果

`tools/test_stage234_tools.py` → `Stage234_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：11 个切片与源 `[start:end)`、字节长度、SHA-256 相等，总字节 6,223；symbol 与起始/长度断言。
4. `restored_js_syntax_valid`：11 个函数切片 `node --check` 全部通过，签名 `function <h>(Pe,Qt){let ... e.Reader`。
5. `decoder_helpers_and_adjacency`：11 行 helper 表、10 field_decoder + 1 message_helper、10/10 相邻（`encoder_span` 以 `..<start>` 结尾）、`_e` 无 encoder、子字段数（2/3/19/2/2/2/3/5/4/10/2）、`fields` 断言。
6. `ma_decoder_subfields`：559 行、104 parent、`field_number==wire_tag>>3`、kind 494/27/23/8/7、parent_decoder 92/12、11 类 pattern 计数、8 个关键行断言。
7. `ma_stage232_crosscheck`：559 行全 match=yes、7 行 repeated_packed、6 个 packed 行断言（含 `AvatarSkillID` 152/154）、`UpdateCamInfo`/`RelationRoomKey`/`AvatarNewSkinItems`/`SvrSocailTeamInfo.Relation` 断言、`_e` 标注 10 行。
8. `helper_pair_map`：15 行、15 组 enc→(target,rows) 断言、`re` 不在子字段配对、inline 11 行、合计 31 行、`D` note、`ct`/`C.u5` renamed 注记。
9. `facts_and_summary`：F-01..F-10 值与 summary 核对。
10. `previous_stage_sentinels_unchanged`：Stage222–233 报告/索引哈希不变（含 Stage233 report `7887bf1a…`、index `e1e46690…`）。

## 8. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage233 | Stage234 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 99% | 99% | 14.85% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 68% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 44% | 46% | 9.20% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 69.25% | — | **69.65%** |

- 说明：Stage234 把 D 提高 2 个百分点（`Ma` 解码侧 104 字段 / 559 行顶层子字段全量对表闭合 + 11 个解码器 helper 切片 + encoder↔decoder 配对双射）；数值为工程范围加权估算。

## 9. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`$a` normalizer 输出对象、`PauseForever`/`Resume` 时序。
2. **未切片的 message decoder helper**：`Q`（PaiWeiCardTeamInfo）、`Nt`（Avatar）、`i`（VoteInfo）、`C.si`（模块 C 的 RelationRoomKey 解码器）——可按需切片并解析其子字段。
3. **嵌套消息解码器展开**：5 个嵌套根之外（如 `PaiWeiCardTeamInfo`、`Avatar`、`VoteInfo`、`PaiWeiCardTeamInfo` 等 message helper）的嵌套子字段未展开为 Stage233 式嵌套表。
4. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
5. **`IsPauseMsgCrossStageGameResult=!0`**：仍无静态赋值（沿用 D）。
6. **归档**：本阶段产物按 Stage220–233 结构上传 GitHub（`recovery_stages/stage234/` + `analysis/stage234/` 镜像）。

## 10. 交付文件清单（scratch/stage234_kit/）

- `README.md`、`inputs/Stage234_Input_Sources.json`
- `tools/stage234_restore.py`、`tools/test_stage234_tools.py`
- `analysis/stage234/Stage234_Progress_Report.md`（本文件）
- `analysis/stage234/Stage234_Source_Index.csv`（11 行）
- `analysis/stage234/Stage234_Decoder_Helpers.csv`（11 行）
- `analysis/stage234/Stage234_Ma_Decoder_Subfields.csv`（559 行；36KB，GitHub 上分 `parts/` 2 片：part1 280 行 + part2 279 行）
- `analysis/stage234/Stage234_Ma_Decoder_Crosscheck.csv`（559 行；39KB，GitHub 上分 `parts/` 2 片：part1 280 行 + part2 279 行）
- `analysis/stage234/Stage234_Helper_Pair_Map.csv`（15 行）
- `analysis/stage234/Stage234_Field_Facts.csv`（10 行）
- `analysis/stage234/Stage234_Machine_Summary.json`
- `analysis/stage234/Stage234_Test_Results.json`
- `restored/functions/codec/65333_<Field>Decoder_<helper>.function.js`（11 个解码器 helper）
