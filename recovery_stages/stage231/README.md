# DDZ Stage231 — OtherInfo helper 编码器 / 全量 104 字段子字段 tag 表 / Ma-Ba 解码交叉校验 Kit

本 kit 为 Stage231 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–230 原始资料**的前提下，承接 Stage230
（`Ba`/`gMK` 外层 104 字段 tag 表 + 8 个 OnRoomNotify 字段表达式 + `re` 金额编码器），把剩余 8 个 **helper 编码器函数**切片还原，
并批量抽取 **全部 104 个 `OtherInfo.Value` 字段的子字段 wire tag**（495 行）以及 **`Ma`/`kCg` 解码器外层 tag 与 `Ba` 编码器的 104/104 交叉校验**：

- **8 个 helper 编码器函数（module 65333，2,682B）**：
  `u`（AppointmentKey：长度字段(tag 8) / AppointmentKey 18 bytes）、`E`（PrivateRoomConfigInfo：SupportOb 8 / MaxRoundNum 16 / LordMaxScore 24）、
  `Z`（PrivateRoomConfigInfoV2：19 个 scalar，SupportOb 8 … ReserveParam 154 bytes）、`Et`（GameMsgInfo/PBGameMsgInfo：GameMsgInfoLen 8 / GameMsgInfoBuffer 18 bytes）、
  `an`（ClientTransparentInfo：TransparentInfoLen 8 / TransparentInfo 18 bytes）、`tn`（ClientTransparentInfo3D：同 `an`）、
  `V`（RelationRoomInfo：Type 8 / InviteSrc 16 / `(0,C.u5)` RelationRoomKey 26 / RoomNumber 32）、`Oe`（PrivateRoomConfigInfoPBVersion：PBConfigLen 8 / PBConfigBuff 18 bytes）。
  `re`（MoneyChange）已在 Stage230 切片；`Ba` 内 11 个 helper 字段至此全部有切片或子字段表。
- **全量 104 字段子字段 tag 表（`Stage231_OtherInfo_Subfields_All.csv`，495 行）**：由 `Ba` inline 片段（93 字段）与 9 个 helper 函数体（11 字段）自动抽取；
  `encoding` 分布：`scalar=441`、`bigint=27`、`message=18`、`repeated_packed=7`、`repeated_message=2`；
  `wire_kind` 分布：`int32=355`、`uint32=72`、`int64=20`、`message=20`、`bytes=7`、`repeated_packed=7`、`uint64=7`、`string=6`、`float=1`；
  **104/104 外层字段均至少解析出 1 个子字段**（`ConfigCardInfo`/`MJCapability` 的 bigint 字段已修正大小写匹配）。
- **`Ma` 解码器外层交叉校验（`Stage231_OtherInfo_Decoder_Crosscheck.csv`，104 行）**：从 `Ma`（`kCg`，68,333B）的
  `case N:if(mn!==TAG)break;gn.<Field>=` 抽取外层字段 tag，与 `Ba` 的 104 个外层 tag **104/104 完全一致**（0 失配）。
- **典型子字段**：`PlayerDetailInfo`（Money 96 int64、Score 192 int64、AvatarSkillID 154 repeated_packed、AvatarNewSkinItems 290 repeated message(ct)、PaiWeiCardTeamInfo 274 message(ee)）；
  `PlayerAvatarTeamChangeInfo.AvatarNewSkinItems`(34, message(ct))；`WQFriendGameInfo.Komi`(21, float，全表唯一 float)；
  `PrivateRoomConfigInfoV2.ReserveParam`(154, bytes)；`RelationRoomInfo.RelationRoomKey`(26, message(C.u5))；
  `PlayerMoneyChangeInfo.MoneyChangeValue/MoneyCurValue`(16/24, bigint)；`ExitPlayerInfo.nStandUpReason`(8)；`PlayerCountNormalItemChangeInfo.ItemChangeReason`(8) 等。
- **事实（`Stage231_Subfield_Facts.csv`，F-01..F-10）**：8 helper 切片 2,682B / 495 子字段行 / 104/104 覆盖 / 11 helper 外层字段 / 0 未用 helper / `Ma`-`Ba` 104/104 / message 20 / bigint 27。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage231_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage231/   Stage231_Progress_Report.md / Stage231_Source_Index.csv / Stage231_OtherInfo_Subfields_All.csv
                     Stage231_OtherInfo_Decoder_Crosscheck.csv / Stage231_Subfield_Facts.csv
                     Stage231_Machine_Summary.json / Stage231_Test_Results.json
restored/functions/  codec/65333_*{u,E,Z,Et,an,tn,V,Oe}*.function.js（8 个 helper 编码器）
inputs/              Stage231_Input_Sources.json
tools/               stage231_restore.py、test_stage231_tools.py
```

## 工具用法

```bash
python tools/stage231_restore.py
python tools/test_stage231_tools.py --out analysis/stage231/Stage231_Test_Results.json
```

## 关键数字

- 还原 **8 个切片 / 2,682 字节**（均为 65333 helper 编码器函数）；全部 `node --check` 通过。
- 表：全量 104 字段子字段 tag 495 行 + `Ma`/`Ba` 外层交叉校验 104 行（104/104 match）。
- 自测 **9/9 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、helper 编码器原文、104 字段子字段覆盖、解码交叉校验、事实计数、旧阶段哨兵未变）。
- `IsPauseMsgCrossStageGameResult=!0` 仍为 0 处（core 全量，Stage230 F-08 沿用）。
