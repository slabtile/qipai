# Stage231 阶段报告：OtherInfo helper 编码器 / 全量 104 字段子字段 tag 表 / Ma-Ba 解码交叉校验

## 0. 阶段范围与约束

**目标**：承接 Stage230（`Ba`/`gMK` 外层 104 字段 tag 表、8 个 OnRoomNotify 字段表达式、`re` 金额编码器、module 20939 配置预设），本阶段补齐：
1. `Ba` 中其余 8 个 **helper 编码器函数**（module 65333）的精确切片（`u`/`E`/`Z`/`Et`/`an`/`tn`/`V`/`Oe`；`re` 已于 Stage230 切片）；
2. **全部 104 个 `OtherInfo.Value` 字段的子字段 wire-tag 表**（`Ba` inline 片段 93 字段 + 9 个 helper 函数体 11 字段，共 495 行）；
3. **`Ma`（`kCg`）解码器外层 tag 与 `Ba`（`gMK`）编码器外层 tag 的 104/104 交叉校验**（`Stage231_OtherInfo_Decoder_Crosscheck.csv`）。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、基线 wxapkg 哈希与 Stage230 的 tag 表（用于对齐校验）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–230 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；tag 表为静态派生分析产物。语义说明为静态分析注记。

## 1. 还原方法与产物

- helper 切片：`fn_span(core, 65333区间, name)` 用 `(?<![A-Za-z0-9_$])function\s+<name>\s*\(` 在 module 65333 内定位，要求唯一命中且等于硬编码 `(start, end)`，`match_brace` 配对函数体。
- 子字段解析（正则与 Stage230 一致并扩展）：
  - inline（`Ba` 93 字段）：`M.<Sub>!==(0|""|!1|!0)&&Qe.uint32(TAG).<fn>(`（scalar）、`M.<Sub>!==BigInt(0)){if(BigInt.as(IntN|UintN)(64,M.<Sub>)!==M.<Sub>)...Qe.uint32(TAG).(u?int64)(M.<Sub>.toString())`（bigint）、
    `M.<Sub>!==void 0&&<helper>(M.<Sub>,Qe.uint32(TAG).fork()).ldelim()`（message）、`Qe.uint32(TAG).fork();for(let v of M.<Sub>)`（repeated_packed）、`for(let v of M.<Sub>)<helper>(v,Qe.uint32(TAG).fork()).ldelim()`（repeated_message）。
  - helper 函数体（`u/E/Z/Et/an/tn/V/Oe/re`）：`Pe.<Sub>(.length)?!==...&&Qt.uint32(TAG).<fn>(`、BigInt 变体、`Pe.<Sub>!==void 0&&((0,C.xxx)|helper)(Pe.<Sub>,Qt.uint32(TAG).fork()).ldelim()`。
- 解码交叉校验：在 `Ma` 区间 `[3337642, 3405975)` 用 `case (\d+):if\(mn!==(\d+)\)break;gn\.([A-Za-z0-9_$]+)=` 抽 104 个外层 case（field↔tag），与 `Ba` 外层 tag 逐字段比对。
- 校验：8 个 `.js` 切片逐一 `node --check` 通过；偏移 / 字节长度 / SHA-256 与源文件逐一对齐；两次重跑输出字节一致。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| helper 编码器函数（function） | 8 | 2,682 | `u` 182 / `E` 213 / `Z` 1282 / `Et` 183 / `an` 187 / `tn` 187 / `V` 281 / `Oe` 167 |
| **合计** | **8** | **2,682** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage231_Source_Index.csv`） |

切片清单：

| module | 符号 | 偏移 [start, end) | 字节 | 备注 |
|---|---|---|---:|---|
| 65333 | `u` | 3240258–3240440 | 182 | AppointmentKey：长度字段(tag 8 int32) + AppointmentKey(18 bytes) |
| 65333 | `E` | 3241724–3241937 | 213 | PrivateRoomConfigInfo：SupportOb(8)/MaxRoundNum(16)/LordMaxScore(24) |
| 65333 | `Z` | 3242879–3244161 | 1282 | PrivateRoomConfigInfoV2：19 个 scalar（SupportOb 8 … ReserveParam 154 bytes） |
| 65333 | `Et` | 3271016–3271199 | 183 | GameMsgInfo/PBGameMsgInfo：GameMsgInfoLen(8)/GameMsgInfoBuffer(18 bytes) |
| 65333 | `an` | 3253697–3253884 | 187 | ClientTransparentInfo：TransparentInfoLen(8)/TransparentInfo(18 bytes) |
| 65333 | `tn` | 3254516–3254703 | 187 | ClientTransparentInfo3D：同 `an` |
| 65333 | `V` | 3266719–3267000 | 281 | RelationRoomInfo：Type(8)/InviteSrc(16)/RelationRoomKey(26 msg `(0,C.u5)`)/RoomNumber(32) |
| 65333 | `Oe` | 3246774–3246941 | 167 | PrivateRoomConfigInfoPBVersion：PBConfigLen(8)/PBConfigBuff(18 bytes) |

## 2. 全量 104 字段子字段 tag 表（495 行）

`Stage231_OtherInfo_Subfields_All.csv`（列：parent, parent_encoding, subfield, wire_tag, field_number, wire_kind, encoding）：

- **覆盖**：104/104 外层字段均至少 1 条子字段；helper 编码的 11 个外层字段（AppointmentKey / PrivateRoomConfigInfo / PrivateRoomConfigInfoV2 / PlayerMoneyChangeInfo / GameMsgInfo / ClientTransparentInfo / PBGameMsgInfo / ClientTransparentInfo3D / PlayerMoneyChangeInfoForGold / RelationRoomInfo / PrivateRoomConfigInfoPBVersion）全部由 helper 函数体解析，8 个 helper 切片无未用项（F-06 = 0）。
- **encoding 分布**：`scalar=441`、`bigint=27`、`message=18`、`repeated_packed=7`、`repeated_message=2`。
- **wire_kind 分布**：`int32=355`、`uint32=72`、`int64=20`、`message=20`、`bytes=7`、`repeated_packed=7`、`uint64=7`、`string=6`、`float=1`。
- **message helper 列表**：`C.u5`（V.RelationRoomKey 26）、`D`、`E`、`Et`、`Lt`、`Oe`、`V`、`Z`、`ae`、`an`、`ct`、`ee`、`tn`、`u`。
- 典型行：
  - `PlayerDetailInfo`：PlayerID 8、PlayerUin 16、Money 96 (int64 bigint)、Score 192 (int64)、MoneyForGold 232 (int64)、AvatarSkillID 154 (repeated_packed)、AvatarNewSkinItems 290 (repeated message(`ct`))、PaiWeiCardTeamInfo 274 (message(`ee`))；
  - `PlayerAvatarTeamChangeInfo.AvatarNewSkinItems` 34 (repeated message(`ct`))；
  - `WQFriendGameInfo.Komi` 21 (float，全表唯一 float 字段)；
  - `PrivateRoomConfigInfoV2.ReserveParam` 154 (bytes)、`RelationRoomInfo.RelationRoomKey` 26 (message(`C.u5`))；
  - `PlayerMoneyChangeInfo`/`ForGold`（via `re`）：MoneyChangeReason 8、MoneyChangeValue 16 (int64 bigint)、MoneyCurValue 24 (int64 bigint)、ServiceTag 32、NoNeedDiBao 40；
  - `ConfigCardInfo.ConfigCardID` 8 (int64)、`MJCapability.MJCapability` 8 (int64)、`ExitPlayerInfo.nStandUpReason` 8、`PlayerCountNormalItemChangeInfo.ItemChangeReason` 8 … IsAirDropBox 56。
- **repeated_packed（7）**：PlayerDetailInfo.AvatarSkillID 154、GameScoreValue.GameScore 10、PrivateTableInfo.PlayerScoreInfo 90、ReliefFundsInfo.MoneyInBox 18、FIXRoundPlayerCntInfo.PlayerCnt 18、PVEStartParam.AdditionItem 18、MJSpecificInfo.RankItem 18。
- **bytes（7）**：AppointmentKey.AppointmentKey 18、PrivateRoomConfigInfoV2.ReserveParam 154、GameMsgInfo.GameMsgInfoBuffer 18、ClientTransparentInfo.TransparentInfo 18、PBGameMsgInfo.GameMsgInfoBuffer 18、ClientTransparentInfo3D.TransparentInfo 18、PrivateRoomConfigInfoPBVersion.PBConfigBuff 18。
- **string（6）**：EnterEndGameReplayKey.EncryptStr 26、WxAppletInfo.WxAppLetOpenID 10 / WxAppLetOpenKey 18、InviteFriendKey.Key 18、RealVoiceInfo.GroupId 10、RelationRoomServerInfo.RoomNumber 10。
- 局限：`ConfigCardInfo` 的嵌套 inline 子消息（`ExtraInfo`，含 Title/Medal/Duan/Star/…/SkillID 等）只解析出顶层 `ConfigCardID`，未递归展开（D）。

## 3. Ma（kCg）解码器外层交叉校验（104 行）

`Stage231_OtherInfo_Decoder_Crosscheck.csv`（列：field, ba_tag, ma_tag, match）：

- `Ma` 的 104 个外层 case（`case N:if(mn!==TAG)break;gn.<Field>=`）与 `Ba` 的 104 个外层 tag **104/104 完全一致**（F-07：104 / 104 match，0 失配）；字段顺序与 Stage230 Tag Map 相同。
- 例：AppointmentKey 10、PlayerMoneyChangeInfo 98、PlayerCountNormalItemChangeInfo 114、PlayerMoneyChangeInfoForGold 698、NextSceneInfo 834 均一一对应。

## 4. 事实（`Stage231_Subfield_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | helper encoder slices | 8 functions / 2682 bytes | u 182, E 213, Z 1282, Et 183, an 187, tn 187, V 281, Oe 167；65333 内唯一 `function <name>(` |
| F-02 | all-104 subfield rows | 495 | 104/104 外层字段；encoding：scalar=441, bigint=27, message=18, repeated_packed=7, repeated_message=2 |
| F-03 | subfield kinds | int32=355, uint32=72, int64=20, message=20, bytes=7, repeated_packed=7, uint64=7, string=6, float=1 | wire_kind 分布 |
| F-04 | fields with subfields | 104 / 104 | inline 93 字段 + helper 11 字段 |
| F-05 | helper-encoded outer fields | 11 | AppointmentKey(u), PrivateRoomConfigInfo(E), PrivateRoomConfigInfoV2(Z), PlayerMoneyChangeInfo(re), GameMsgInfo(Et), ClientTransparentInfo(an), PBGameMsgInfo(Et), ClientTransparentInfo3D(tn), PlayerMoneyChangeInfoForGold(re), RelationRoomInfo(V), PrivateRoomConfigInfoPBVersion(Oe) |
| F-06 | unused helper slices | 0 | 8 个 helper 切片全部被解析引用 |
| F-07 | Ma decoder cross-check | 104 / 104 match | Ma (kCg) 外层 case vs Ba (gMK) 外层 tag；0 失配 |
| F-08 | message subfields | 20 | helper 调用集合：C.u5, D, E, Et, Lt, Oe, V, Z, ae, an, ct, ee, tn, u |
| F-09 | bigint subfields | 27 | int64/uint64 带 BigInt 范围检查（含 re 的 MoneyChangeValue/MoneyCurValue 2 项） |
| F-10 | Stage231 restored slices | 8 slices / 2682 bytes | 仅 8 个 helper 编码器（表为分析产物） |

## 5. 证据等级

- **A 静态源码（本阶段新增）**：8 个 helper 切片（2,682B）偏移精确、`node --check` 通过；495 行子字段表与 104 行交叉校验收均由原文正则自动抽取并与 Stage230 外层表对齐。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。TLV/字段实际编解码未运行验证。
- **C 交叉印证**：`Ma`/`Ba` 104/104 外层 tag 一致；104/104 外层字段均有子字段；11 个 helper 字段的 helper 函数均已切片（`re` Stage230，其余 8 个 Stage231）；
  Stage229 OnRoomNotify 处理器读取的子字段名（ItemID/ItemSeq/ItemCurCount/ItemValidTime/ExitPlayerInfo.nStandUpReason/NextSceneID/CurAvatar/PreAvatar/CurAvatarNewSkinInfo/RoomNumber）全部在子字段表中命中。
- **D 未确定**：`ConfigCardInfo.ExtraInfo` 等嵌套 inline 子消息未递归展开；`Ma`/`$a` 的子字段未做全量交叉校验（仅外层）；`IsPauseMsgCrossStageGameResult=!0` 仍无静态赋值（Stage230 沿用）；运行时编解码未观测。

## 6. 自测结果

`tools/test_stage231_tools.py` → `Stage231_Test_Results.json`：**9/9 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：8 个切片与源 `[start:end)`、字节长度、SHA-256 相等；总字节 2,682。
4. `restored_js_syntax_valid`：8 个 `.js` 切片 `node --check` 全部通过。
5. `helper_encoders_restored`：u/Et/an/tn/Oe 全文全等；E/Z/V 关键子句与长度断言（Z 1282、V 281、E 213）。
6. `subfield_table_covers_all_104_fields`：495 行、104 个 parent、field_number==wire_tag>>3、encoding 计数、关键子字段（PlayerDetailInfo Money/AvatarSkillID/AvatarNewSkinItems、Komi float、ReserveParam、RelationRoomKey、MoneyChangeValue/MoneyCurValue、ConfigCardID、MJCapability、nStandUpReason、ItemChangeReason、ClientTransparentInfo3D）、11 个 helper parent、与 Stage230 Tag Map 字段集合一致。
7. `decoder_crosscheck_matches_encoder`：104 行全 match=yes、ba_tag==ma_tag、顺序与 Stage230 Tag Map 相同。
8. `stage231_facts_counted`：F-01..F-10 值与关键 evidence；summary 字段核对。
9. `previous_stage_sentinels_unchanged`：Stage222–230 报告/索引哈希不变。

## 7. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage230 | Stage231 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 96% | 98% | 14.70% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 68% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 40% | 41% | 8.20% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 68.00% | — | **68.50%** |

- 说明：Stage231 把 A 提高 2 个百分点（全量 104 字段子字段 tag 表 + `Ma`/`Ba` 解码编码交叉校验），D 提高 1 个百分点（字段级 wire 语义 + helper 编码器切片）；
  数值为工程范围加权估算，非字节级源码恢复率或最终交付率。

## 8. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`PauseForever`/`Resume` 时序、`Value` 编解码。
2. **嵌套 inline 子消息**：`ConfigCardInfo.ExtraInfo` 等 1-2 处嵌套消息未递归展开（D）。
3. **`IsPauseMsgCrossStageGameResult=!0` 来源**：仍无静态赋值（沿用 D）。
4. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
5. **归档**：本阶段产物按 Stage220–230 结构上传 GitHub（`recovery_stages/stage231/` + `analysis/stage231/` 镜像）。

## 9. 交付文件清单（scratch/stage231_kit/）

- `README.md`、`inputs/Stage231_Input_Sources.json`
- `tools/stage231_restore.py`、`tools/test_stage231_tools.py`
- `analysis/stage231/Stage231_Progress_Report.md`（本文件）
- `analysis/stage231/Stage231_Source_Index.csv`（8 行）
- `analysis/stage231/Stage231_OtherInfo_Subfields_All.csv`（495 行；>28KB，GitHub 上分为 `parts/` 2 个分片）
- `analysis/stage231/Stage231_OtherInfo_Decoder_Crosscheck.csv`（104 行）
- `analysis/stage231/Stage231_Subfield_Facts.csv`（10 行）
- `analysis/stage231/Stage231_Machine_Summary.json`
- `analysis/stage231/Stage231_Test_Results.json`
- `restored/functions/codec/`（8 个 helper 编码器 `.function.js`）
