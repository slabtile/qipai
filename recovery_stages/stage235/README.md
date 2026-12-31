# DDZ Stage235 — 嵌套消息编解码双表（31 根 → 192 行 ×2 侧）+ 10 个嵌套 helper 函数 Kit

本 kit 为 Stage235 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–234 原始资料**的前提下，把 Stage232 完整表（559 行）中
`encoding ∈ {message, repeated_message}` 的 **31 个嵌套消息根**（23 message + 8 repeated_message）递归展开为 **Ba 编码侧 + Ma 解码侧双表**，
并补齐 10 个嵌套 helper 函数切片（6 编码 + 4 解码，5,929B）。

- **31 个嵌套消息根**（`Stage235_Nested_Roots.csv`）：编码侧形式 inline **11**（已含 Stage232 嵌套表 5 根：`PlayerDetailTLV`/`MatchInfo`/`TeamList`/`ExtraInfo`/`SyncInfo`；
  新增 6 根：`OpnInfo`/`RewardList`/`Ticket`/`PlayerMatchRankInfo`/`Actors`/`Members`）+ helper **20**（13 个 encoder helper：`u E Z Oe Et an tn V`（Stage231）+ `D Lt Gt ee ct ae`（本阶段））；
  解码侧形式 inline **12**（11 + `UpdateCamInfo`，D 编码但解码 inline）+ helper **19**（12 个 decoder helper：`a L ce Ke kt en ft H Tt`（Stage234）+ `Fe Q Nt i`（本阶段））。
  **1 个根未展开**：`RelationRoomInfo.RelationRoomKey`（encoder `C.u5` / decoder `C.si` 属模块 C，不在模块 65333）→ 30/31 根展开。
- **递归展开（depth 2..5）双侧各 192 行**：depth `2=133, 3=24, 4=32, 5=3`；encoding `scalar=148, bigint=11, message=19, repeated_message=8, repeated_packed=6`；
  scalar 类型 `int32=103, uint32=32, bytes=11, string=2`；嵌套 inline 消息递归、helper 消息只记一行不展开（与 Stage232/233 口径一致）。
- **交叉校验 192/192 match**（`Stage235_Nested_Crosscheck.csv`，0 missing / 0 extra / 0 kind mismatch / scalar 类型逐行相等）；
  Stage232 嵌套 62 行（5 根）为 192 行编码侧的子集（**62/62**）。
- **10 个嵌套 helper 切片（5,929B，全部 `node --check` 通过）**：编码侧 6 个 `D`(186B) `Lt`(1364B) `Gt`(124B) `ee`(310B) `ct`(206B) `ae`(208B) = 2,398B；
  解码侧 4 个 `Fe`(310B) `Q`(470B) `Nt`(381B) `i`(2370B) = 3,531B。
  **5 组相邻 encoder→decoder 配对**（encoder 结束 == decoder 起始）：`Gt→Fe`、`ee→Q`、`ct→Tt`（Tt 于 Stage234 切片）、`ae→Nt`、`Lt→i`；`D` 解码为 inline（无配对函数）。
- **嵌套 message helper 配对表（`Stage235_Nested_Pair_Map.csv`，4 行）**：`C.u5→C.si`(1)、`Gt→Fe`(4)、`an→en`(1)、`inline→inline`(21)，合计 27 行 = 192 行中 message/repeated_message 总数，0 冲突。
- **事实（`Stage235_Field_Facts.csv`，F-01..F-10）**：31 根；192+192 行；192/192 match；62/62 子集；10 函数/5,929B；5/5 相邻；3 对 + inline；30/31 根展开；跨阶段闭合。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage235_Source_Index.csv`），不是原作者工程源码。
> 表为静态派生分析产物；嵌套双表为静态编解码文本解析，未在运行时观测。

## 目录结构

```
analysis/stage235/   Stage235_Progress_Report.md / Stage235_Source_Index.csv / Stage235_Nested_Helpers.csv
                     Stage235_Nested_Roots.csv / Stage235_Nested_Encoder_Subfields.csv
                     Stage235_Nested_Decoder_Subfields.csv / Stage235_Nested_Crosscheck.csv
                     Stage235_Nested_Pair_Map.csv / Stage235_Field_Facts.csv
                     Stage235_Machine_Summary.json / Stage235_Test_Results.json
restored/functions/codec/  10 个嵌套 helper（65333_<Msg>Encoder_<h>.function.js / Decoder_<h>.function.js）
inputs/              Stage235_Input_Sources.json
tools/               stage235_restore.py、test_stage235_tools.py
```

## 工具用法

```bash
python tools/stage235_restore.py
python tools/test_stage235_tools.py --out analysis/stage235/Stage235_Test_Results.json
```

## 关键数字

- 还原 **10 个切片 / 5,929 字节**（6 encoder + 4 decoder）；全部 `node --check` 通过。
- 表：根 31 行 + 编码子字段 192 行 + 解码子字段 192 行 + 交叉校验 192 行 + helper 10 行 + 配对表 4 行 + 事实 10 行。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、10 helper 与相邻配对、31 根、192 编码行、192 解码/交叉行、配对表与事实、旧阶段哨兵未变）。
- 跨阶段闭合：Stage232 嵌套 62 ⊂ 192；Stage234 顶层 559 不变；Stage234 配对表扩展 `Gt→Fe`；编码/解码两侧 192 键逐行一致。
