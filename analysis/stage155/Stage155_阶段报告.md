# Stage155 阶段报告：QuickChat 原始配置设备提取目标与 ADB 脚本

## 本阶段完成

1. 复核资料库设备文件列表，确认 QuickChatVoiceCfg.pbbin.mina 与 UIGameDecorationCfg3D.pbbin.app3d 的设备缓存路径。
2. 确认当前资料库只有设备文件路径清单和派生的 QuickChatDisplay 映射 CSV，没有两个 pbbin 原始二进制。
3. 新增 Windows ADB 批处理脚本，一次性提取 QuickChatVoiceCfg、UIGameDecorationCfg3D 和已知 MD5 sidecar，并计算本地 MD5/SHA256。

## 为什么这两个原始文件不可替代

- QuickChatVoiceCfg.pbbin.mina：真正包含 CQuickChatDetail.ID、SoundID、CDNDownloadPath，以及各 QuickChatDisplay/QuickChatIDs 的运行时配置记录。
- UIGameDecorationCfg3D.pbbin.app3d：包含 DialectItemID 对应的 extAttrDialect、downloadUrl、包文件名等方言资源配置。
- 只有这两个二进制才能完成 QuickChatID → Detail.SoundID → 方言 Item → OGG/MP3/Bundle 的实际映射；Stage153 显示映射 CSV 不能替代它们。

## 新增文件

- DDZ_QuickChat_Config_Extraction_Targets.csv：4 个目标文件/sidecar 的设备路径、优先级和用途。
- Extract_QuickChat_Config_From_Device.bat：Windows ADB 提取脚本。
- Stage155_阶段报告.md。

## 进度估算

- 原始配置提取准备子任务：**100%**（路径已确认、脚本已准备）。
- QuickChatVoiceCfg 原始数据解码子任务：**55%**（等待原始文件）。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 从设备提取 QuickChatVoiceCfg.pbbin.mina 并上传。
2. 从设备提取 UIGameDecorationCfg3D.pbbin.app3d 及其 MD5 sidecar 并上传。
3. 解码 SoundID/CDNDownloadPath 和 extAttrDialect/downloadUrl。
4. 获取四个 split-chat Bundle 二进制并复用 Stage144–147 解析器。
5. 获取 native launcher/ServiceDownload/DDZPath 实现或运行时请求日志。

## 下一阶段（Stage156）

在等待原始配置文件期间，继续对已验证的 BGM AssetBundle Container、Catalog BundleName、AssetBundle m_Name 和 QuickChat 显示映射做一致性检查；同时检查是否存在能独立恢复 split-chat 的 Addressables ResourceLocation/ProviderData 记录。
