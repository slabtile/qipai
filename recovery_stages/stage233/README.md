# DDZ Stage233 — $a（V4p）OtherInfo normalizer 全量还原 + 24 个 normalizer helper / Ma 嵌套解码器交叉校验 Kit

本 kit 为 Stage233 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–232 原始资料**的前提下，从模块 65333（game.js）
还原 `$a`（`V4p`）OtherInfo normalizer 全函数（37,126B，拆 2 段）、24 个 normalizer helper 函数（9,718B），
并建立 104 字段 normalizer 表达式映射表、OnRoomNotify 关联字段 normalizer 表，以及 `Ma` 嵌套解码器对 Stage232 62 行嵌套子字段的交叉校验表。

- **`$a` normalizer 全函数（37,126B，abs 3406017..3443143）**：`function $a(Pe){...return Qt...,Qt}`，104 个 `Qt.<Field>=` 赋值。
  因单文件 37KB 超出单次推送体量，按顶层 `;` 语句边界（abs 3424229，紧邻 `;` 3424228 之后）切成 2 段精确切片：
  part1 18,212B（`var` 声明列表 + 前 48 个字段 normalizer），part2 18,914B（字段 49..104 + 末尾 `,Qt}`）。
  两段直接拼接 == 源文件 `[3406017:3443143)`，整体 `node --check` 通过。
- **104 字段 normalizer 表达式（`Stage233_Normalizer_Field_Map.csv`）**：83 个 inline 形式（80 个 `ctor()` 默认对象 + 3 个对象字面量默认：
  `LogoutPlayerInfo`、`OBMatchInfo`、`RtiEventScope`）+ 21 个 helper 形式（19 个不同 helper：`ht`×2 → `PlayerMoneyChangeInfo`/`PlayerMoneyChangeInfoForGold`，
  `Ut`×2 → `GameMsgInfo`/`PBGameMsgInfo`，其余 17 个各 1 次）。表达式合计 32,406 字符；字段顺序与 Stage229 还原的 `_a` 默认值 104 字段顺序**逐项一致**。
- **24 个 normalizer helper 函数切片（9,718B）**：19 个 helper 形式 helper（`At B In Li Ot Se Ut We Xi bt de ht li me ne o qe ye yt`）
  + 5 个 inline 表达式 helper（`Ct` 头像 normalizer、`Wt`/`An`/`N`/`Zn` 默认对象构造器）。全部为模块 65333 内唯一定义、`node --check` 通过。
  最大：`In` 2,078B（BaseGameCfgData，37 字段）、`bt` 1,945B（PlayerDetailInfo，36 字段）、`We` 1,131B（PrivateRoomConfigInfoV2，19 字段）。
- **OnRoomNotify 关联字段 normalizer（`Stage233_OnRoomNotify_Field_Normalizers.csv`，9 行）**：Stage229 的 8 个 OnRoomNotify TLV 字段全部命中 `$a` 表达式：
  `ExitPlayerInfo`(tag 162, TLV 10013, case 4, inline/`An`)、`PlayerMoneyChangeInfo`(98, 10006, case 11, helper/`ht`)、
  `PlayerMoneyChangeInfoForGold`(698, 10058, case 11, helper/`ht`)、`PlayerCountNormalItemChangeInfo`(114, 10007, case 15, helper/`me`)、
  `PlayerAvatarChangeInfo`(122, 10031, case 23, inline/`Wt`+`Ct`)、`UpdateTransparentInfo`(666, 20014, case 24, helper/`li`)、
  `RelationRoomServerInfo`(730, 10060, case 25, inline/`N`)、`NextSceneInfo`(834, 10067, case 35, inline/`Zn`)；
  另附关联字段 `RelationRoomInfo`(706, helper/`ye`)。
- **`Ma` 嵌套解码器交叉校验（`Stage233_Ma_Nested_Crosscheck.csv`，62 行）**：递归解析 5 个嵌套 inline 消息解码器，
  与 Stage232 的 62 行嵌套子字段表按 `(path, subfield, wire_tag)` 比对 **62/62 一致**（0 missing / 0 extra）：
  `scalar=42, bigint=6, message=8, repeated_message=4, repeated_packed=2`（与 Stage232 encoding 分布相同）；
  解码器 wire 明细 `int32=40`（含 2 个 repeated_packed 元素类型）、`inline=11`、`int64=5`、`bytes=3`、`uint64=1`、`uint32=1`、`helper:en=1`。
  注记：`ExtraInfo.SkillID` 解码器同时接受单值 tag 64 与 packed tag 66；`AvatarList` 同 24/26；`TransparentInfo` 解码器 helper `en` 对应编码器 helper `an`（Stage232 wire_kind `message(an)`）。
- **事实（`Stage233_Field_Facts.csv`，F-01..F-10）**：`$a` 37,126B/2 段；104 字段（83 inline/21 helper-form）；24 helper/9,718B；21 helper-form 字段/19 helper；Ma 62/62；Ma kind 分布；wire 明细；8 个 OnRoomNotify TLV 字段；26 切片/46,844B；跨阶段闭合。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage233_Source_Index.csv`），不是原作者工程源码。
> 表为静态派生分析产物；`Ma` 交叉校验为静态解码器文本解析，未在运行时观测。

## 目录结构

```
analysis/stage233/   Stage233_Progress_Report.md / Stage233_Source_Index.csv / Stage233_Normalizer_Field_Map.csv
                     Stage233_Normalizer_Helpers.csv / Stage233_OnRoomNotify_Field_Normalizers.csv
                     Stage233_Ma_Nested_Crosscheck.csv / Stage233_Field_Facts.csv
                     Stage233_Machine_Summary.json / Stage233_Test_Results.json
restored/functions/codec/  65333_Value_normalizer__a.part1of2.function.js / part2of2.function.js
                           65333_*Normalizer_*.function.js（24 个 helper；含 *Default_Wt/An/N/Zn）
inputs/              Stage233_Input_Sources.json
tools/               stage233_restore.py、test_stage233_tools.py
```

## 工具用法

```bash
python tools/stage233_restore.py
python tools/test_stage233_tools.py --out analysis/stage233/Stage233_Test_Results.json
```

## 关键数字

- 还原 **26 个切片 / 46,844 字节**：`$a` 2 段 37,126B + 24 个 helper 函数 9,718B；全部 `node --check` 通过（`$a` 以两段拼接后整体校验）。
- 表：normalizer 字段 104 行（83 inline / 21 helper-form）+ helper 24 行 + OnRoomNotify 字段 9 行 + Ma 嵌套交叉校验 62 行 + 事实 10 行。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、字段映射与 `_a` 顺序一致、24 helpers、Ma 62/62、OnRoomNotify 9 行、事实与摘要、旧阶段哨兵未变）。
- 跨阶段闭合：`$a` 字段顺序 == Stage229 `_a` 默认顺序（104/104）；Ma 嵌套 62 == Stage232 嵌套 62；8 个 Stage229 OnRoomNotify TLV 字段全部有 `$a` normalizer 表达式（外层 tag 取自 Stage230 表）。
