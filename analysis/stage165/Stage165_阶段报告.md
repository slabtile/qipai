# Stage165 阶段报告：QuickChat DialectItemID → QuickChatID → SoundID 运行时链路

## 本阶段完成

扩大检查 ModuleInGameBase、ModuleOutGame、ModuleBase 和 ModuleBaseDDZ 的 QuickChat 运行时代码索引，恢复 DialectItemID、QuickChatIDs、CQuickChatDetail.ID、SoundID 与 OGG 路径之间的调用关系。

## 已还原的 ID 流程

1. 玩家数据提供 DialectItemID；ModuleInGameBase 在显示游戏聊天语音项时把该 ID 传入 ShowQuickChatVoiceItems。
2. ModuleOutGame.TryGetVoiceIDsByDialectItemID 在 QuickChatVoiceCfg.CQuickChatDisplay 中查找 Items 包含该 DialectItemID 的记录，并返回该记录的 QuickChatIDs；SituationID==0 的记录用于默认项。
3. QuickChatIDs 用作 CQuickChatDetail.ID 的查找键。
4. ModuleOutGame 的 SoundID 反向查找逻辑遍历 CQuickChatDetail，读取 detail.SoundID；当 SoundID 与请求值一致时返回对应 detail.ID。
5. ModuleBase.GetQuickChatDetailPaths 从 detail 解析 SoundID，构造 Sound/{Dialect_Package}/Chat_{SoundID}.ogg；找不到本地资源时调用 DownloadDialect。
6. CQuickChatDetail 还包含 CDNDownloadPath 字段，说明配置本身可以携带独立 CDN 路径信息。

## 关键结论

现在可以明确区分四种 ID：
- DialectItemID：玩家/方言包选择项 ID。
- QuickChatIDs：显示项对应的 QuickChat detail ID 列表。
- CQuickChatDetail.ID：详情记录主键。
- CQuickChatDetail.SoundID：实际 Chat_N.ogg 文件编号。

此前将 QuickChatIDs 与 Chat_N 数字直接比较是不正确的；真正需要读取的是 QuickChatVoiceCfg 中 CQuickChatDetail.SoundID。Stage154 的 11 个数字重合仅为数值巧合，不能用作绑定证据。

## 新增文件

- DDZ_QuickChat_Runtime_ID_Flow_Evidence.csv：8 条跨模块调用证据与字段关系。
- Stage165_阶段报告.md。

## 进度估算

- QuickChat 运行时 ID 关系还原子任务：**95%**（调用链已恢复，配置记录值尚缺）。
- QuickChat 实际 SoundID/下载 URL 数据恢复子任务：**55%**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取 QuickChatVoiceCfg.pbbin.mina，填充 CQuickChatDisplay.Items/QuickChatIDs 与 CQuickChatDetail.ID/SoundID/CDNDownloadPath 的真实值。
2. 获取 UIGameDecorationCfg3D.pbbin.app3d，恢复 DialectItemID 与方言包 downloadUrl/filename 的真实关联。
3. 获取四个 split-chat Bundle 二进制，确认各 Container key 与 AudioClip PathID。
4. 恢复 DownloadDialect、ServiceDownload、launcher/native 的真实 URL 与缓存逻辑。
5. 将 QuickChatID → SoundID → Catalog OGG → split-chat Container → AudioClip bytes 闭环。

## 下一阶段（Stage166）

基于此运行时链路，继续从现有 126 条 QuickChatDisplay 派生映射中提取所有 DialectItemID/QuickChatID 组合，按 SituationID 和默认项归类，并生成一份原始 pbbin 到手后可直接填充 SoundID 的待匹配模板；同时核对 17 个 PlayCardVoiceFileNames 与基础 Man/Woman OGG 路径。
