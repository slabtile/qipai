# Stage154 阶段报告：QuickChatID、SoundID 与出牌语音路径分层核对

## 本阶段完成

基于 Stage135 Protobuf Schema、Stage153 的 126 条 QuickChatDisplay 派生映射，以及 Stage131 Catalog VoicePath/ChatPath 索引，按字段语义拆开 ID 空间，避免把 QuickChatID、Dialect Item ID 和 SoundID 混为一谈。

## 字段语义确认

- CQuickChatDisplay.QuickChatIDs：QuickChat 详情记录的查找 ID。
- CQuickChatDisplay.Items：逗号分隔的 Dialect Item ID。
- CQuickChatDetail.ID：详情记录主键/查找键。
- CQuickChatDetail.SoundID：实际语音文件 ID，才用于 Sound/Man 或 Sound/Woman 的 Chat_{SoundID}.ogg 路径。
- PlayCardVoiceFileNames：出牌语音文件名列表，不属于 Chat_N 数字 ID。

## QuickChatID 与 Catalog Chat_N 数字交叉

- QuickChatID 唯一值：1376。
- Catalog Chat_N 唯一数字 ID：90。
- 数字值重合：11 个。

**这 ${overlap} 个数字重合不能作为 SoundID 映射。** 因为 QuickChatID 与 SoundID 是 CQuickChatDetail 中两个不同字段；当前派生显示映射只包含 QuickChatIDs 和 Items，没有实际 CQuickChatDetail.SoundID。

## 出牌语音文件名精确映射

- PlayCardVoiceFileNames 不同名称：17。
- Catalog 中精确匹配的 OGG 路径：34。
- 男女基础目录均有匹配：是。

文件名集合：Order, NoOrder, Rob2, chaojijiabei, buyao2, dani2, baojing1, shunzi, zhadan, wangzha, NoRob, Rob3, buyao3, dani3, jiabei, Share, baojing2。

## 新增文件

- DDZ_QuickChatID_Catalog_ChatPath_Overlap_Audit.csv：1,376 个 QuickChatID 与 Catalog Chat_N 数字 ID 的逐项审计。
- DDZ_PlayCardVoiceName_CatalogPath_Crosswalk.csv：PlayCardVoiceFileNames 与男女 OGG 路径的精确映射。
- Stage154_阶段报告.md。

## 进度估算

- QuickChatDisplay 字段语义与出牌语音路径交叉子任务：**100%**（基于已提取 schema 和派生表）。
- QuickChatID → CQuickChatDetail.SoundID 真实映射子任务：**45%**（缺少原始 pbbin 详情记录）。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取 QuickChatVoiceCfg.pbbin.mina 原始二进制，提取全部 CQuickChatDetail.ID/Text/SoundID/CDNDownloadPath。
2. 获取 UIGameDecorationCfg3D.pbbin.app3d，恢复 DialectItemID → downloadUrl/package filename。
3. 将真实 SoundID 与 Catalog Chat_N OGG 路径以及 split-chat Bundle Container key 对接。
4. 取得四个 split-chat Bundle 二进制并验证候选内部名称。
5. 恢复 WX Provider/native 下载 URL。

## 下一阶段（Stage155）

继续利用已验证的字段分层，重点检查 QuickChatVoiceCfg 原始二进制是否已在其他已上传资源、缓存归档或导出文件中出现；若没有，完善设备侧精确提取目标及校验清单，并继续完成可独立验证的出牌语音和方言包资源清单。
