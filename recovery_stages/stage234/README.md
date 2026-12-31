# DDZ Stage234 — `Ma` 全量顶层解码器子字段对表（104 字段 / 559 行）+ 11 个解码器 helper 函数 / 编码器-解码器配对 Kit

本 kit 为 Stage234 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–233 原始资料**的前提下，从模块 65333 的 `Ma`（`OtherInfo.Value` 解码器，abs 3337642..3405975）
解析全部 104 个外层字段解码器（92 个内联 IIFE + 12 个 helper 解码字段），抽取 **559 行顶层子字段**并与 Stage232 完整表逐行比对（559/559 match）；
同时还原 **11 个解码器 helper 函数**（6,223B）并验证 **10 个 encoder→decoder 相邻配对**、派生 message 子字段的 **encoder helper → decoder helper 配对表**。

- **`Ma` 顶层子字段 559 行（`Stage234_Ma_Decoder_Subfields.csv`）**：104 字段 = **92 个 inline IIFE 解码器**（`gn.<Field>=(function(R,L){...})(M,M.uint32())`）
  + **12 个 helper 解码字段**（`gn.<Field>=<helper>(M,M.uint32())`，由 10 个解码器 helper 函数 `a L ce Ke en ft J H _e kt` 覆盖；`J`×2 字段 `PlayerMoneyChangeInfo`/`PlayerMoneyChangeInfoForGold`，`kt`×2 字段 `GameMsgInfo`/`PBGameMsgInfo`）。
  kind 分布 `scalar=494, bigint=27, message=23, repeated_message=8, repeated_packed=7`（与 Stage232 encoding 分布完全一致）。
  **非对称**：`SvrSocailTeamInfo` 在 `Ba` 为 inline 编码、在 `Ma` 用 helper `_e` 解码（10 行单独标注）。
- **与 Stage232 全量交叉校验（`Stage234_Ma_Decoder_Crosscheck.csv`，559 行）**：按 `(parent, subfield, wire_tag)` 比对 **559/559 match**（0 missing / 0 extra / 0 mismatch）；
  兼容规则：scalar/bigint 与 `ma_detail` 直等；repeated_packed 记元素类型与单值/打包 tag（`AvatarSkillID` 152/154、`GameScore` 8/10、`PlayerScoreInfo` 88/90、`MoneyInBox` 16/18、`AdditionItem`/`RankItem`/`PlayerCnt` 16/18）；
  message/repeated_message 按派生配对表（14 对 + inline，31 行全覆盖，0 冲突）判定。
- **Stage234 新增 5 类解码器模式（8 行闭合）**：`repeated_helper_message`（`.push(Tt(R,R.uint32()))`，2 行）、
  `repeated_packed_int32_end`（switch 末尾 `}}` 无 `break;`，2 行）、`repeated_packed_bigint`（`push(ea(R.int64()))`，2 行）、
  `repeated_packed_single_field`（单字段 `if(k>>>3==N){...}` 无 switch，1 行：`GameScore`）、`qualified_helper_message`（`(0,C.si)(R,R.uint32())`，1 行：`RelationRoomKey`）。
- **11 个解码器 helper 函数切片（6,223B，全部 `node --check` 通过）**：10 个 field decoder（5,842B）+ 1 个 message helper `Tt`（381B，AvatarNewSkinItem 解码器）。
  **10 个 encoder→decoder 相邻配对**（encoder 结束偏移 == decoder 起始偏移）：`u→a`、`E→L`、`Z→ce`、`Oe→Ke`、`an→en`、`tn→ft`、`ct→Tt`、`re→J`、`V→H`、`Et→kt`；
  `_e` 为 decoder-only（Ba 实例为 inline 编码）。
- **配对表（`Stage234_Helper_Pair_Map.csv`，15 行）**：`C.u5→C.si`、`D→inline`、`E→L`、`Et→kt`、`Lt→i`、`Oe→Ke`、`V→H`、`Z→ce`、`ae→Nt`、`an→en`、`ct→Tt`(3 行)、`ee→Q`(2 行)、`tn→ft`、`u→a` + `inline→inline`(11 行)；合计 31 行 = Stage232 message/repeated_message 子字段总数。
- **事实（`Stage234_Field_Facts.csv`，F-01..F-10）**：559 行/104 字段；559/559 match；kind 分布；11 helper/6,223B；10/10 相邻；14 对 + inline；8 行新模式的分布；pattern 分布；SvrSocailTeamInfo 非对称；跨阶段闭合。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage234_Source_Index.csv`），不是原作者工程源码。
> 表为静态派生分析产物；`Ma` 解析为静态解码器文本解析，未在运行时观测。

## 目录结构

```
analysis/stage234/   Stage234_Progress_Report.md / Stage234_Source_Index.csv / Stage234_Decoder_Helpers.csv
                     Stage234_Ma_Decoder_Subfields.csv / Stage234_Ma_Decoder_Crosscheck.csv
                     Stage234_Helper_Pair_Map.csv / Stage234_Field_Facts.csv
                     Stage234_Machine_Summary.json / Stage234_Test_Results.json
                     parts/Stage234_Ma_Decoder_Subfields.part1of2.csv / part2of2.csv
                     parts/Stage234_Ma_Decoder_Crosscheck.part1of2.csv / part2of2.csv
restored/functions/codec/  11 个解码器 helper 函数（65333_<Field>Decoder_<helper>.function.js）
inputs/              Stage234_Input_Sources.json
tools/               stage234_restore.py、test_stage234_tools.py
```

> `Stage234_Ma_Decoder_Subfields.csv`（559 行，36KB）与 `Stage234_Ma_Decoder_Crosscheck.csv`（559 行，39KB）因单次推送体量在 GitHub 上以 `parts/` 2 片保存
> （每片重复表头；`part1` 280 行 + `part2` 279 行，按行拼接即得全表）。

## 工具用法

```bash
python tools/stage234_restore.py
python tools/test_stage234_tools.py --out analysis/stage234/Stage234_Test_Results.json
```

## 关键数字

- 还原 **11 个切片 / 6,223 字节**（10 field decoder + 1 message helper `Tt`）；全部 `node --check` 通过。
- 表：Ma 顶层子字段 559 行 + 交叉校验 559 行 + 解码器 helper 11 行 + 配对表 15 行 + 事实 10 行。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、helper 与相邻配对、559 行解析、559/559 交叉校验、配对表、事实与摘要、旧阶段哨兵未变）。
- 跨阶段闭合：Stage231 外层 104/104；Stage232 完整表 559 == Ma 顶层 559；Stage233 嵌套 62 行为这 559 行中 5 个嵌套根的子集；10 个 encoder/decoder helper 在模块 65333 中首尾相邻。
