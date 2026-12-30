# Stage232 阶段报告：OtherInfo 子字段补全（修正 Stage231 遗漏）与嵌套 inline 子消息还原

## 0. 阶段范围与约束

**目标**：承接 Stage231（`Ba`/`gMK` 全量 104 字段子字段 495 行、8 个 helper 编码器切片、`Ma`/`Ba` 外层 104/104 交叉校验），本阶段：
1. **修正 Stage231 子字段抽取遗漏**并从 `Ba` 重算完整顶层子字段表（495 → **559 行**，+64）；
2. **还原 5 个嵌套 inline 子消息编码表达式**（`Ba` 精确子串，5,755B）并递归抽取其子字段（**62 行**，最大深度 5）；
3. 用 `Qe.uint32(` 调用计数审计对 93 个 inline 字段做**覆盖率闭合校验**（93/93 一致）。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、基线 wxapkg 哈希与 Stage231 的表/工具（作为基线与 helper 解析复用）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–231 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；tag 表为静态派生分析产物。语义说明为静态分析注记。

## 1. 还原方法与产物

- **嵌套切片**：对 `M.<Sub>!==void 0&&(function(` 起点，`match_brace` 取内层函数体，尾随 `)(M.<Sub>,Qe.uint32(TAG).fork()).ldelim()` 定位结束；与硬编码 `(start, end, outer_tag)` 三元组 `assert` 相等。
- **顶层完整表**：在 Stage231 的 5 个 inline 正则（scalar/bigint/message/rep_packed/rep_msg）之外，新增 3 个遗漏模式：
  - `M.<X>.length!==0&&Qe.uint32(N).bytes(M.<X>)`（`.length` bytes）；
  - `M.<X>!==void 0&&(function(v,w=e.Writer.create()){...})(M.<X>,Qe.uint32(N).fork()).ldelim()`（inline message）；
  - `for(let x of M.<X>)(function(v,w=e.Writer.create()){...})(x,Qe.uint32(N).fork()).ldelim()`（repeated inline message）。
  helper 编码的 11 个字段沿用 Stage231 `parse_helper`（含 `.length` 变体）。
- **递归嵌套解析**：`parse_nested_body(core, base, text, var, wr, path, depth)` 按层用「消息变量名/Writer 变量名」匹配 scalar、`.length` bytes、bigint、helper message、inline message、repeated inline message、repeated_packed 并在嵌套 inline message 上递归。
- **审计**：对 93 个 inline 顶层字段统计 `Qe.uint32(` 出现次数并与子字段行数比较（`Stage232_Qe_Audit.csv`）。
- 校验：5 个 `.js` 切片逐一 `node --check` 通过；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| nested_field_encoder（`Ba` 子串） | 5 | 5,755 | 5 个嵌套 inline 子消息编码表达式 |
| **合计** | **5** | **5,755** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage232_Source_Index.csv`） |

切片清单：

| module | 符号（父字段.子字段） | 偏移 [start, end) | 字节 | 外层 tag |
|---|---|---|---:|---:|
| 65333 | `PlayerDetailInfo.PlayerDetailTLV` | 3289288–3291565 | 2277 | 226 |
| 65333 | `VirtualMatchInfo.MatchInfo` | 3307421–3309328 | 1907 | 10 |
| 65333 | `TeamMatchInfo.TeamList` | 3315618–3316185 | 567 | 42 |
| 65333 | `ConfigCardInfo.ExtraInfo` | 3328080–3328701 | 621 | 18 |
| 65333 | `NtfSocailTeamInfoSyncInfo.SyncInfo` | 3336597–3336980 | 383 | 18 |

## 2. Stage231 遗漏修正与完整顶层表（559 行）

`Stage232_OtherInfo_Subfields_Complete.csv`（559 行，列同 Stage231）；`Stage232_Subfield_Delta.csv`（64 行，含 `delta_category`）：

- **delta 总计 64 行**（Stage231 495 + 64 = 559）：
  - `bytes_length_guard` **53**：`.length!==0` 的 bytes 字段（如 `CompeteBuffer.CompeteBuffer(18)`、`TDR2PBTClientInfo.Nick(18)/OSVersion(106)/Terminal(122)/OpenID(138)/HeadUrl(154)`、`PlayerDetailInfo.Nick(58)/OpenID(122)/HeadUrl(186)/IdentInfo(210)`、
    `LocationInfo.Nation(26)/Province(42)/City(58)/District(74)/Town(90)/Village(106)/Street(122)/StreetNum(138)`、`PrivateTableInfo.TableKey(18)/TablePassword(34)/Reserve(122)`、`SvrSocailTeamInfo.ResultStr(34)`、`TeamSvrTransparentData.Data(18)`、`FarmTLVPBInfo.Data(18)` 等）；
  - `inline_message` **5**：`PlayerDetailInfo.PlayerDetailTLV(226)`、`VirtualMatchInfo.MatchInfo(10)`、`TeamMatchInfo.TeamList(42)`、`ConfigCardInfo.ExtraInfo(18)`、`NtfSocailTeamInfoSyncInfo.SyncInfo(18)`；
  - `repeated_inline_message` **6**：`VirtualMatchInfo.OpnInfo(26)`、`TaoDouInfo.RewardList(50)`、`MatchTicket.Ticket(18)`、`MatchPersistVirtualFixRoundInfo.PlayerMatchRankInfo(66)`、`StoryInfo.Actors(50)`、`SvrSocailTeamInfo.Members(66)`。
- **完整表分布**：encoding `scalar=494, bigint=27, message=23, repeated_message=8, repeated_packed=7`；
  wire_kind `int32=355, uint32=72, bytes=60, message=31, int64=20, repeated_packed=7, uint64=7, string=6, float=1`（共 559）。
- **Qe 审计（`Stage232_Qe_Audit.csv`，93 行）**：每个 inline 字段的 `Qe.uint32(` 调用数 == 子字段行数，**93/93 一致**（合计 511 个 inline 子字段；另 48 个 helper 子字段在 11 个 helper 字段上）。
  Stage231 时有 10 个字段计数不符（PlayerDetailInfo/VirtualMatchInfo/TaoDouInfo/MatchTicket/MatchPersistVirtualFixRoundInfo/TeamMatchInfo/ConfigCardInfo/StoryInfo/SvrSocailTeamInfo/NtfSocailTeamInfoSyncInfo），本阶段全部闭合。

## 3. 嵌套 inline 子消息递归子字段（62 行）

`Stage232_Nested_Subfields.csv`（列：path, depth, subfield, wire_tag, field_number, wire_kind, encoding）：

- 分布：depth 2=25、3=14、4=20、5=3（最大深度 5）；encoding `scalar=42, message=8, bigint=6, repeated_message=4, repeated_packed=2`；共 38 个不同消息 path。
- **ConfigCardInfo.ExtraInfo**（10 行，depth 2）：Title 8、Medal 16、Duan 24、Star 32、AvatarID 40、AvatarLevel 48、SkillNum 56、SkillID 66 (repeated_packed)、AvatarSkinID 72、AvatarType 80。
- **VirtualMatchInfo.MatchInfo**（15 行，depth 2–3）：PlayerCnt 8、MatchRank 16、MatchScore 24 (int64)、GameCnt 32、GameItem 42 (repeated message，内部 GameResult 8 / GameScore 16 int64 / SysReFillValue 24 int64 / PlayerRebuyValue 32 int64)、IsMatchFinish 48、PrizeCnt 56、PrizeItem 66 (repeated message，ItemID 8 / ItemCount 16)、CarryScore 72 (int64)。
- **TeamMatchInfo.TeamList**（7 行，depth 2–4）：TeamNum 8、TeamInfo 18 (repeated) → PlayerNum 8、TeamPlayerInfo 18 (repeated) → Uin 8 / TeamLeader 16 / SeatID 24。
- **NtfSocailTeamInfoSyncInfo.SyncInfo**（2 行，depth 2–3）：SocialTeamUpdateCam 10 → TransParentDataLen 8、TransParentData 18 (bytes)。
- **PlayerDetailInfo.PlayerDetailTLV**（25 行，depth 2–5）：Type 8、Len 16、Value 26 → HL3DMJ3DMJPlayInfo 10（Gender 8、AvatarNum 16、AvatarList 26 repeated_packed、SectionScoreInfo 34 → CurSectionScore 8/EnterSectionScore 16/ProtectSection 24、IsSupportSectionScore 40、PrivateRoomScore 48、InitModel 56 uint64、HasPrivilegeBPName 64）、DNPlayInfo 18（VipLevel 8）、DDZPlayInfo 26（AvatarType 8、AvatarSkinId 16、TransparentLen 24、TransparentInfo 34 message(an)、ExtraInfoBufLen 40、ExtraInfoBuf 50 bytes）、SoPlayerInfo 34（PlayerInfoLen 8、PlayerInfo 18 bytes）。

## 4. 事实（`Stage232_Field_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | nested inline submessage slices | 5 slices / 5755 bytes | PlayerDetailTLV 2277 (tag 226), MatchInfo 1907 (tag 10), TeamList 567 (tag 42), ExtraInfo 621 (tag 18), SyncInfo 383 (tag 18) |
| F-02 | complete top-level subfield rows | 559 | Stage231 495 + Stage232 delta 64；encoding scalar=494, bigint=27, message=23, repeated_message=8, repeated_packed=7 |
| F-03 | Stage231 gap categories | 64 rows | bytes_length_guard=53, inline_message=5, repeated_inline_message=6；Stage231 inline 正则缺 `.length` / inline / repeated-inline 三类 |
| F-04 | nested subfield rows | 62 | 5 个嵌套子消息，最大深度 5；depth d2=25, d3=14, d4=20, d5=3 |
| F-05 | Qe.uint32 call audit (inline fields) | 93 / 93 match | 每个 inline 段 `Qe.uint32(` 计数 == 子字段行数；mismatches 0 |
| F-06 | complete wire_kind distribution | int32=355, uint32=72, bytes=60, message=31, int64=20, repeated_packed=7, uint64=7, string=6, float=1 | 559 行完整表 |
| F-07 | ConfigCardInfo.ExtraInfo | 10 subfields | Title(8) Medal(16) Duan(24) Star(32) AvatarID(40) AvatarLevel(48) SkillNum(56) SkillID(66,repeated_packed) AvatarSkinID(72) AvatarType(80) |
| F-08 | PlayerDetailTLV depth | depth 5 | PlayerDetailTLV(226) → Value(26) → HL3DMJ3DMJPlayInfo(10) → SectionScoreInfo(34) → CurSectionScore/EnterSectionScore/ProtectSection |
| F-09 | TeamMatchInfo.TeamList | 7 nested rows | TeamNum(8)、TeamInfo(18)→PlayerNum(8)、TeamPlayerInfo(18)→Uin(8)/TeamLeader(16)/SeatID(24) |
| F-10 | Stage232 restored slices | 5 slices / 5755 bytes | 仅 5 个嵌套 inline 子消息编码表达式（表为分析产物） |

## 5. 证据等级

- **A 静态源码（本阶段新增）**：5 个嵌套编码表达式切片（5,755B）偏移精确、`node --check` 通过；559 行顶层表 + 64 行 delta + 62 行嵌套表 + 93 行审计均由原文正则自动抽取，并经 `Qe.uint32(` 计数闭合校验。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。TLV/字段编码未运行验证。
- **C 交叉印证**：Stage231 495 行全部保留（`s231_keys ∪ delta_keys == full_keys`、无交集）；`Qe.uint32(` 计数与 93 个 inline 字段完全一致；嵌套重复/消息字段 tag 与前缀 `Qe.uint32(N)` 一一对应。
- **D 未确定**：`Ma` 解码器的嵌套子字段未做全量交叉校验（仅外层 104/104 于 Stage231）；`$a`（`V4p`）未展开；`IsPauseMsgCrossStageGameResult=!0` 仍无静态赋值（沿用 D）；运行时未观测。

## 6. 自测结果

`tools/test_stage232_tools.py` → `Stage232_Test_Results.json`：**9/9 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：5 个切片与源 `[start:end)`、字节长度、SHA-256 相等；总字节 5,755。
4. `restored_js_syntax_valid`：5 个 `.js` 切片 `node --check` 全部通过。
5. `nested_field_encoders_restored`：5 个切片首尾文本与关键子串断言（含 tag 226/10/42/18/18 收尾）。
6. `complete_subfield_table_and_delta`：559 行、104 parent、field_number==wire_tag>>3、encoding 计数 494/27/23/8/7、20 个关键行断言、delta 64（53/5/6）、`s231 ∪ delta == complete` 且无交集。
7. `nested_subfields_complete`：62 行、depth 25/14/20/3、encoding 42/8/6/4/2、26 个关键嵌套 path 断言、5 个根前缀。
8. `qe_uint32_audit_and_facts`：93 行全 match=yes、子字段合计 511；F-01..F-10 值与 summary 核对。
9. `previous_stage_sentinels_unchanged`：Stage222–231 报告/索引哈希不变。

## 7. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage231 | Stage232 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 98% | 99% | 14.85% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 68% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 41% | 42% | 8.40% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 68.50% | — | **68.85%** |

- 说明：Stage232 把 A 提高 1 个百分点（完整顶层 559 行 + Qe 计数审计闭合 + 5 个嵌套子消息切片/递归表），D 提高 1 个百分点（嵌套字段级 wire 语义）；数值为工程范围加权估算。

## 8. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`PauseForever`/`Resume` 时序、`Value` 编解码。
2. **`Ma` 嵌套子字段交叉校验**：本轮只做顶层外层 104/104；解码器嵌套子字段（`case` 内层）未逐字段比对。
3. **`$a`（`V4p`）normalizer 未展开**；`IsPauseMsgCrossStageGameResult=!0` 来源仍无静态赋值。
4. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
5. **归档**：本阶段产物按 Stage220–231 结构上传 GitHub（`recovery_stages/stage232/` + `analysis/stage232/` 镜像）。

## 9. 交付文件清单（scratch/stage232_kit/）

- `README.md`、`inputs/Stage232_Input_Sources.json`
- `tools/stage232_restore.py`、`tools/test_stage232_tools.py`
- `analysis/stage232/Stage232_Progress_Report.md`（本文件）
- `analysis/stage232/Stage232_Source_Index.csv`（5 行）
- `analysis/stage232/Stage232_OtherInfo_Subfields_Complete.csv`（559 行；31KB，GitHub 上分 `parts/` 2 片）
- `analysis/stage232/Stage232_Subfield_Delta.csv`（64 行）
- `analysis/stage232/Stage232_Nested_Subfields.csv`（62 行）
- `analysis/stage232/Stage232_Qe_Audit.csv`（93 行）
- `analysis/stage232/Stage232_Field_Facts.csv`（10 行）
- `analysis/stage232/Stage232_Machine_Summary.json`
- `analysis/stage232/Stage232_Test_Results.json`
- `restored/data/nested_fields/`（5 个 `.data.js`）
