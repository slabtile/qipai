# DDZ Stage232 — OtherInfo 子字段补全（修正 Stage231 遗漏）/ 嵌套 inline 子消息还原 Kit

本 kit 为 Stage232 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–231 原始资料**的前提下，修正 Stage231
子字段抽取的三处遗漏并补全 `OtherInfo.Value`（`Ba`/`gMK`）全部子字段；同时把 5 个**嵌套 inline 子消息**编码表达式从 `Ba` 中切片还原，并递归抽取其子字段。

- **Stage231 遗漏修正（+64 行 → 559 行）**：Stage231 只用 `!==0|""|!1|!0` 匹配 inline scalar，漏掉 3 类：
  - `.length!==0` 的 bytes 长度守卫字段 **53 行**（如 `CompeteBuffer.CompeteBuffer(18)`、`PlayerDetailInfo.Nick(58)/OpenID(122)/HeadUrl(186)/IdentInfo(210)`、`LocationInfo.Nation(26)…StreetNum(138)`、`SvrSocailTeamInfo.ResultStr(34)`、`PrivateTableInfo.TableKey(18)/TablePassword(34)` 等）；
  - 顶层 **inline 嵌套消息 5 行**：`PlayerDetailInfo.PlayerDetailTLV(226)`、`VirtualMatchInfo.MatchInfo(10)`、`TeamMatchInfo.TeamList(42)`、`ConfigCardInfo.ExtraInfo(18)`、`NtfSocailTeamInfoSyncInfo.SyncInfo(18)`；
  - **repeated inline 消息 6 行**：`VirtualMatchInfo.OpnInfo(26)`、`TaoDouInfo.RewardList(50)`、`MatchTicket.Ticket(18)`、`MatchPersistVirtualFixRoundInfo.PlayerMatchRankInfo(66)`、`StoryInfo.Actors(50)`、`SvrSocailTeamInfo.Members(66)`。
  - 校验：`Qe.uint32(` 调用计数审计 **93/93 inline 字段完全一致**（Stage231 有 10 个字段计数不符，修复后为 0）。
- **完整顶层子字段表**（`Stage232_OtherInfo_Subfields_Complete.csv`，559 行）：104 个外层字段，encoding 分布 `scalar=494, bigint=27, message=23, repeated_message=8, repeated_packed=7`；
  wire_kind 分布 `int32=355, uint32=72, bytes=60, message=31, int64=20, repeated_packed=7, uint64=7, string=6, float=1`。
  `Stage232_Subfield_Delta.csv`（64 行）逐条列出相对 Stage231 的增量与类别。
- **5 个嵌套 inline 子消息切片（5,755B，`Ba` 精确子串）**：
  `PlayerDetailInfo.PlayerDetailTLV`（2,277B，外层 tag 226）、`VirtualMatchInfo.MatchInfo`（1,907B，tag 10）、`TeamMatchInfo.TeamList`（567B，tag 42）、
  `ConfigCardInfo.ExtraInfo`（621B，tag 18）、`NtfSocailTeamInfoSyncInfo.SyncInfo`（383B，tag 18）。
- **递归嵌套子字段表**（`Stage232_Nested_Subfields.csv`，62 行）：5 个嵌套子消息递归展开（最大深度 5）：
  `ConfigCardInfo.ExtraInfo` 10 项（Title 8 … SkillID 66 repeated_packed … AvatarType 80）；`VirtualMatchInfo.MatchInfo`（PlayerCnt 8、MatchScore 24 int64、GameItem 42 重复、PrizeItem 66 重复、CarryScore 72）；
  `TeamMatchInfo.TeamList`（TeamNum 8、TeamInfo 18 重复 → TeamPlayerInfo 18 重复 → Uin 8/TeamLeader 16/SeatID 24）；`NtfSocailTeamInfoSyncInfo.SyncInfo`（SocialTeamUpdateCam 10 → TransParentDataLen 8/TransParentData 18 bytes）；
  `PlayerDetailInfo.PlayerDetailTLV`（2226→2277B 表达式：Value 26 → HL3DMJ3DMJPlayInfo 10 / DNPlayInfo 18 / DDZPlayInfo 26 / SoPlayerInfo 34 → SectionScoreInfo 34 …，深度 5）。
- **事实（`Stage232_Field_Facts.csv`，F-01..F-10）**：5 嵌套切片 5,755B / 559 行完整表 / 64 行增量 / 62 行嵌套 / Qe 审计 93/93 / wire_kind 分布 / ExtraInfo 10 项 / PlayerDetailTLV 深度 5 / TeamList 7 行。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage232_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage232/   Stage232_Progress_Report.md / Stage232_Source_Index.csv / Stage232_OtherInfo_Subfields_Complete.csv
                     Stage232_Subfield_Delta.csv / Stage232_Nested_Subfields.csv / Stage232_Qe_Audit.csv
                     Stage232_Field_Facts.csv / Stage232_Machine_Summary.json / Stage232_Test_Results.json
restored/data/       nested_fields/*.data.js（5 个嵌套 inline 子消息编码表达式）
inputs/              Stage232_Input_Sources.json
tools/               stage232_restore.py、test_stage232_tools.py
```

## 工具用法

```bash
python tools/stage232_restore.py
python tools/test_stage232_tools.py --out analysis/stage232/Stage232_Test_Results.json
```

## 关键数字

- 还原 **5 个切片 / 5,755 字节**（嵌套 inline 子消息编码表达式）；全部 `node --check` 通过。
- 表：完整顶层子字段 559 行（Stage231 495 + 增量 64）+ 嵌套子字段 62 行（深度 2..5）+ Qe 审计 93 行。
- 自测 **9/9 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、5 个嵌套切片原文、完整表与增量、嵌套子字段、Qe 审计与事实、旧阶段哨兵未变）。
- 修正 Stage231 的抽取遗漏（`.length` bytes / inline message / repeated inline message 三类，共 64 行）。
