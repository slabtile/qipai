# Stage166 阶段报告：QuickChat Detail 填充模板与 DialectItemID/QuickChatID 关系展开

## 本阶段完成

基于 126 条 QuickChatDisplay 派生记录和 Stage165 已恢复的运行时逻辑，生成等待原始 QuickChatVoiceCfg pbbin 的 Detail 填充模板与 DialectItemID → QuickChatID 关系表。

## 统计

- QuickChatDisplay 源记录：126。
- 唯一 QuickChat Detail ID：1376。
- QuickChatID 在 Display 中出现次数：1977。
- 展开的 Situation/DialectItemID/QuickChatID 关系行：3003。
- 其中默认项/无 Items 关系行：12。
- 具有 DialectItemID 关联的关系行：2991。

## 使用方式

- Detail 填充模板的 detail_id 对应 CQuickChatDetail.ID。
- 原始 pbbin 到手后，将 SoundID、Text、TextPc、isAudition、TagName、SceneLimited、CDNDownloadPath 填入对应行。
- DialectItemID 关系表根据 ModuleOutGame.TryGetVoiceIDsByDialectItemID 的逻辑展开：只要 Items 包含某个 DialectItemID，该 Display 行的 QuickChatIDs 即适用于该 Item。
- SoundID 确认后，才能生成 Sound/{Dialect_Package}/Chat_{SoundID}.ogg 的实际路径。

## 新增文件

- DDZ_QuickChat_Detail_Resolution_Template.csv：每个唯一 Detail ID 一行，保留显示上下文并预留原始 pbbin 字段。
- DDZ_QuickChat_DialectItem_QuickChatID_Relation.csv：SituationID/DialectItemID/QuickChatID 关系展开。
- Stage166_阶段报告.md。

## 进度估算

- QuickChat Display → Detail ID/Item 关系模板：**100%**。
- 原始 SoundID/CDNDownloadPath 值恢复：**55%**（等待 pbbin 二进制）。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取 QuickChatVoiceCfg.pbbin.mina 并填充 SoundID/CDNDownloadPath。
2. 获取 UIGameDecorationCfg3D.pbbin.app3d 并恢复 DialectItemID 对应方言包 URL/文件名。
3. 获取四个 split-chat Bundle 二进制并完成 Container/AudioClip 映射。
4. 恢复 native DownloadDialect/ServiceDownload/launcher URL。
5. 将 172 个缓存方言包纳入 SHA256 Master Manifest。
