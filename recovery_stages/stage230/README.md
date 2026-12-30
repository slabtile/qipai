# DDZ Stage230 — OtherInfo.Value wire-tag 表 / 关键字段编码器 / 配置预设模块还原 Kit

本 kit 为 Stage230 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–229 原始资料**的前提下，承接 Stage229
（`OtherInfo.Value` 默认结构 `_a` 104 字段 + OnRoomNotify case 处理器），把 Stage229 未展开的 module 65333
`OtherInfo.Value` 实际编码（`Ba`/`gMK`，52,832B）按字段级拆出**wire-tag 映射表**与 8 个 OnRoomNotify 关键字段的编码表达式，
并还原 `re` 金额编码器与 module 20939 配置预设模块：

- **module 20939 整体（12,389 chars / 12,393B）**：`t.d(be,{Kv:()=>Ie,mV:()=>We})`。`class We` 为发牌批次配置（`PlayerNum/CardNumPerDeal/MaxDealCount/CenterOffset`，`IsStartOfBatch`）；
  `class Ie` 为静态配置预设（`Reset()` 及 3 组预设对象）。三处 `IsPauseMsgCrossStageGameResult=!1` 位于 rel 2493/7200/9416（abs 1248001/1252708/1254924），全模块无 `=!0`。
- **`re` 金额编码器（65333，720B）**：`MoneyChangeReason(8 int32)`、`MoneyChangeValue(16 int64)`、`MoneyCurValue(24 int64)`（均带 `BigInt.asIntN(64)` 越界抛错）、`ServiceTag(32 int32)`、`NoNeedDiBao(40 uint32)`。
  被 `Ba` 中 `PlayerMoneyChangeInfo`(98) 与 `PlayerMoneyChangeInfoForGold`(698) 两个字段复用。
- **8 个 OnRoomNotify 字段的外层编码表达式（`Ba` 精确子串）**：
  `PlayerCountNormalItemChangeInfo`(114)、`UpdateTransparentInfo`(666)、`RelationRoomServerInfo`(730)、`NextSceneInfo`(834)、
  `PlayerAvatarChangeInfo`(122)、`ExitPlayerInfo`(162)、`PlayerMoneyChangeInfo`(98)、`PlayerMoneyChangeInfoForGold`(698)。
- **OtherInfo 外层 wire-tag 表（`Stage230_OtherInfo_Tag_Map.csv`，104 行）**：由 `Ba` 的 `Pe.<Field>!==void 0&&` 守卫按声明顺序抽取，
  tag 自 10 起以 8 递增至 834（字段号 1..104，wire_type 恒为 2 length-delimited）；与 Stage229 `_a` 的 104 字段集合与顺序完全一致；
  编码风格 inline 93 + helper 11（helper：`u` AppointmentKey、`E` PrivateRoomConfigInfo、`Z` PrivateRoomConfigInfoV2、`re` 两个 MoneyChange、
  `Et` GameMsgInfo/PBGameMsgInfo、`an` ClientTransparentInfo、`tn` ClientTransparentInfo3D、`V` RelationRoomInfo、`Oe` PrivateRoomConfigInfoPBVersion）。
- **子字段 tag 表（`Stage230_OtherInfo_Subfield_Tags.csv`，25 行）**：6 个 inline 片段 + `re` 的子字段：
  `PlayerCountNormalItemChangeInfo` 7 项（ItemChangeReason 8 … IsAirDropBox 56）、`UpdateTransparentInfo` 5 项（Uin 8、ClientTransparentInfo 26、ClientTransparentInfo3D 42 …）、
  `RelationRoomServerInfo` 2 项（RoomNumber 10 string、OwnerUin 16）、`NextSceneInfo` 1 项（NextSceneID 8）、`PlayerAvatarChangeInfo` 4 项（ChangeType 8、CurAvatar 18、PreAvatar 26、CurAvatarNewSkinInfo 34）、
  `ExitPlayerInfo` 1 项（nStandUpReason 8）、`re` 5 项。
- **事实（`Stage230_Field_Codec_Facts.csv`，F-01..F-10）**：104 外层字段 / tag 10..834 / inline 93 + helper 11 / 8 字段 tag / 25 子字段 / int64 越界检查 /
  module 20939 12,389 chars / `IsPauseMsgCrossStageGameResult=!0` 在 core 为 0 处 / `Ba/Ma/$a` 仍未整函数切片 / 10 切片 15,393B。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage230_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage230/   Stage230_Progress_Report.md / Stage230_Source_Index.csv / Stage230_OtherInfo_Tag_Map.csv
                     Stage230_OtherInfo_Subfield_Tags.csv / Stage230_Field_Codec_Facts.csv
                     Stage230_Machine_Summary.json / Stage230_Test_Results.json
restored/modules/    module_20939_GameConfigPresets.module.js
restored/functions/  codec/65333_MoneyChangeEncoder_re.function.js
restored/data/       otherinfo_fields/*.data.js（8 个字段编码表达式）
inputs/              Stage230_Input_Sources.json
tools/               stage230_restore.py、test_stage230_tools.py
```

## 工具用法

```bash
python tools/stage230_restore.py
python tools/test_stage230_tools.py --out analysis/stage230/Stage230_Test_Results.json
```

## 关键数字

- 还原 **10 个切片 / 15,393 字节**：module 20939（12,393B）+ `re`（720B）+ 8 个字段编码表达式（2,280B）；全部 `node --check` 通过。
- 表：外层 tag 104 行（tag 10..834，inline 93 / helper 11）+ 子字段 tag 25 行。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、module 20939、`re` 编码器、8 字段表达式、外层 tag 表与 `_a` 对齐、子字段与事实、旧阶段哨兵未变）。
- `IsPauseMsgCrossStageGameResult=!0` 仍为 0 处（core 全量），Stage227 D 项维持。
