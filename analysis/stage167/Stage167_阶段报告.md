# Stage167 阶段报告：QuickChat 场景/方言/派对角色多路选择矩阵

## 本阶段完成

继续分析 ModuleOutGame 和 ModuleInGameBase 的 QuickChat 选择函数，确认 QuickChatVoiceCfg 并非只有普通 DialectItemID 映射，而是包含场景、派对角色和语音包覆盖等多路选择。

## 已恢复的选择矩阵

1. CQuickChatDisplay：SituationID + Items(DialectItemID) → QuickChatIDs；SituationID==0 作为默认列表。
2. CSpecialSceneQuickChatDisplay：SceneIDs(SceneID) → QuickChatIDs。
3. CPartyQuickChatDisplay：SceneIDs + AvatarID(PartyAvatarID) → QuickChatIDs。
4. CQuickChatDetail：QuickChatID/Detail.ID → SoundID，并可提供 CDNDownloadPath。
5. 玩家数据的 DialectItemID 进入游戏内语音项选择；玩家 ReservedList[7] 也会写入 DialectID。
6. ServicePlayerSound.PlayChatVoiceByChatID 会调用 FindVoicePackByTalkID；非默认 voice pack 可能覆盖玩家当前 DialectItemID 对应的语音包。

## 重要结论

完整的 QuickChat 语音选择至少包含四个维度：SceneID、DialectItemID、PartyAvatarID、TalkID/VoicePack。只按 CQuickChatDisplay.Items 解析，会漏掉特殊场景和派对角色的语音列表。

因此 QuickChatVoiceCfg 原始 pbbin 不仅要提取 CQuickChatDetail，还要同时提取 CQuickChatDisplay、CSpecialSceneQuickChatDisplay 和 CPartyQuickChatDisplay。

## 新增文件

- DDZ_QuickChat_Selector_Matrix.csv：6 条配置表/运行时选择路径矩阵。
- Stage167_阶段报告.md。

## 进度估算

- QuickChat 多路选择运行时逻辑还原子任务：**100%**（代码调用关系层面）。
- 原始配置值及 SoundID/CDNDownloadPath 填充子任务：**55%**（等待 pbbin）。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取 QuickChatVoiceCfg.pbbin.mina，恢复所有四类选择表的真实记录。
2. 获取 UIGameDecorationCfg3D.pbbin.app3d，恢复 DialectItemID 到资源包 URL/文件名。
3. 获取四个 split-chat Bundle 二进制并完成 Container/AudioClip 映射。
4. 恢复 DownloadDialect、ServiceDownload、launcher/native 下载实现。
5. 将 QuickChat 选择矩阵与实际 SoundID、OGG 路径、Bundle Container key 建立最终关系。
