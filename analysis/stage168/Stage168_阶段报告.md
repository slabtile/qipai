# Stage168 阶段报告：QuickChatVoiceCfg 根配置表覆盖矩阵

## 本阶段完成

把 ModuleBaseDDZ 的 QuickChatVoiceCfg 根解码器表清单、Stage135 CQuickChatDetail Protobuf 字段 Schema，以及 Stage165–167 运行时选择函数合并，建立 9 张子表的 schema 覆盖矩阵。

## 表结构覆盖

- 根配置共 9 张表：CQuickChatTag、CQuickChatDetail、CQuickChatDisplay、CShopQuickChat、CAvatarGameActionQuickChat、CSpecialSceneQuickChatDisplay、CPartyQuickChatDisplay、CClassicQuickChatDisplay、CFarmQuickChat。
- CQuickChatDetail：字段 Schema 已恢复，包含 ID、Text、TextPc、SoundID、isAudition、TagName、versionRanges、versionRangesPc、SceneLimited、CDNDownloadPath。
- CQuickChatDisplay：运行时已确认 SituationID、Items、QuickChatIDs。
- CSpecialSceneQuickChatDisplay：运行时已确认 SceneIDs、QuickChatIDs。
- CPartyQuickChatDisplay：运行时已确认 SceneIDs、AvatarID、QuickChatIDs。
- 其余五张表目前只有根表名/字段号，字段结构尚未恢复。

## CDNDownloadPath 使用情况

CDNDownloadPath 已确认存在于 CQuickChatDetail 的 Protobuf Schema；当前已提取的 JS 关键词索引没有发现其运行时读取/使用位置。不能据此认定字段未使用，可能由 native DownloadDialect/ServiceDownload 读取，或只在特定客户端流程使用。

## 新增文件

- DDZ_QuickChatVoiceCfg_Table_Coverage.csv：9 张根子表、字段号、已知字段与覆盖状态。
- Stage168_阶段报告.md。

## 进度估算

- QuickChatVoiceCfg 根表清单与已知字段覆盖：**100%**（现有 JS 可见范围）。
- 9 张子表完整 Protobuf schema：**约 45%**（1 张完整、3 张部分、5 张待恢复）。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取 QuickChatVoiceCfg.pbbin.mina，恢复 9 张表的真实记录值和剩余字段。
2. 获取 UIGameDecorationCfg3D.pbbin.app3d，恢复方言包元数据字段。
3. 查明 CDNDownloadPath 是否由 native 下载层消费。
4. 获取四个 split-chat Bundle 二进制，完成 Container/AudioClip 解析。
5. 获取 native launcher/ServiceDownload/DDZPath 的实现或运行时请求日志。
