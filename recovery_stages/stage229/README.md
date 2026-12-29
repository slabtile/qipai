# DDZ Stage229 — OnRoomNotify case 处理器 / 槽位暂停原因 / Value 默认结构还原 Kit

本 kit 为 Stage229 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–228 原始资料**的前提下，
补齐 Stage225 只还原 `OnRoomNotify` 主循环与 `OnGameStart`（case 5）后的全部 **GameEvent case 处理器**，闭合 Stage228 遗留的
`resolveHoldReason(slotName)` 动态暂停原因映射，并还原 module 65333 `OtherInfo.Value` 的默认消息结构 `_a`（104 字段）：

- **25143 `OnRoomNotify` case 处理器（17 个，2,883B）**：`OnOtherSitdown`(case 3)、`OnOtherStandUp`(4，TLV 10013)、`OnGameEnd`(6)、
  `OnOtherReadyResult`(7)、`OnRelogin`(9，空)、`OnOffLine`(10，空)、`OnMoneyChange`(11，TLV 10006/10058)、`OnKicked`(12)、
  `OnFriendRoomClose`(20)、`OnPrivateRoomRenew`(22)、`OnAvatarChange`(23，TLV 10031)、`OnAvatarTeamChange`(32)、
  `OnSocialTeamInfoChange`(26-29)、`OnNotifyFriendRoomVote`(30)、`OnNotifyFriendRoomVoteResult`(31)、`OnNotifySocialTeamSyncInfo`(33-34)、
  `OnPrivateRoomNeedReEnter`(35，TLV 10067)。`OnGameStart`(5) 已在 Stage225；inline TLV case 15/24/25 与 no-op case 21 仍在 Stage225 `OnRoomNotify` 内。
- **OnRoomNotify case 映射表**（`Stage229_OnRoomNotify_Case_Map.csv`，22 行）：26 个 case 标签 → 处理器/内联 TLV/效果/还原引用；
  内联 TLV：15→10007 `PlayerCountNormalItemChangeInfo`（`Storage.UpdateItemInfoWithTimeInner`、`emit(13026)`/`emit(109093)`）、
  24→20014 `UpdateTransparentInfo`（`emit(109094)`）、25→10060 `RelationRoomServerInfo`（`SetRoomInfoRoomNum` + `emit(109095)`）。
- **36050 槽位暂停原因（2 切片）**：`resolveHoldReason(d){var c;return(c=a.SLOT_HOLD_REASON_MAP[d])!=null?c:n.n.GiveCardAnim}`（88B）；
  `a.SLOT_HOLD_REASON_MAP={...}`（506B，8 项）：`WAIT_NVWA_SKILL_GIVE_ANIM/WAIT_NVWA_LIANSHI_ANIM/WAIT_NVWA_FINAL_CARDTYPE_ANIM → HeroCardLianShiBuTianAnim(165)`、
  `WAIT_ZHOUYU_FIRE_ANIM/WAIT_ZHOUYU_FINAL_CARDTYPE_ANIM → HeroCardChiKongLieYanAnim(171)`、`WAIT_LIBAI_GIVE_ANIM → HeroCardLiBaiLuoBiChengZhangAnim(167)`、
  `WAIT_XIXI_POISON → FightSkillXiXiBianXingShiJi(74)`、`WAIT_XIAOQIAO_INFECT → FightSkillXiaoQiao(75)`；未命中回退 `GiveCardAnim(30)`。
- **module 65333 `OtherInfo.Value` 默认结构 `_a`（2,552B，104 字段）**：`function _a(){return{AppointmentKey:void 0, CompeteBuffer:void 0, ..., NextSceneInfo:void 0}}`；
  含 `PlayerCountNormalItemChangeInfo`、`UpdateTransparentInfo`、`RelationRoomServerInfo`、`NextSceneInfo` 等 case 15/24/25/35 用到的字段。
  实际编解码函数 `gMK=Ba`（52,832B）、`kCg=Ma`（68,333B）、`V4p=$a`（37,126B）因体积过大未切片，仅记录事实（F-08）。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage229_Source_Index.csv`），不是原作者工程源码。

## 目录结构

```
analysis/stage229/   Stage229_Progress_Report.md / Stage229_Source_Index.csv / Stage229_OnRoomNotify_Case_Map.csv
                     Stage229_Case_Codec_Facts.csv / Stage229_Machine_Summary.json / Stage229_Test_Results.json
restored/methods/    room_notify/ 17 个；slot_hold/ 1 个
restored/data/       36050_SLOT_HOLD_REASON_MAP.data.js
restored/functions/  codec/65333_Value_default__a.function.js
inputs/              Stage229_Input_Sources.json
tools/               stage229_restore.py、test_stage229_tools.py
```

## 工具用法

```bash
python tools/stage229_restore.py
python tools/test_stage229_tools.py --out analysis/stage229/Stage229_Test_Results.json
```

## 关键数字

- 还原 **20 个切片 / 6,029 字节**：room_notify 17（2,883B）+ slot_hold 2（594B）+ codec 1（2,552B）；全部 `node --check` 通过。
- `OnRoomNotify` 26 个 case 标签、18 个处理器方法（17 本阶段 + `OnGameStart` Stage225）、3 个内联 TLV case、1 个 no-op。
- 自测 **9/9 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、case 处理器、槽位映射、Value 默认、case 映射与事实、旧阶段哨兵未变）。
- Stage228 的遗留动态原因已闭合：`resolveHoldReason(slotName) = SLOT_HOLD_REASON_MAP[slotName] ?? GiveCardAnim(30)`。
