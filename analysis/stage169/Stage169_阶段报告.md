# Stage169 阶段报告：设备缓存 Bundle 清单与聊天音频缺口确认

## 本阶段完成

从资料库 输出.txt 的设备缓存目录清单提取唯一 .bundle 文件名，并与 Catalog BundleName Index、BundleDeps key 做交叉核对。

## 设备快照结果

- 设备列表中唯一 .bundle 文件：18 个。
- 其中包含 commonui_chat_group 与 socialteam_commonuigroup 两个聊天 UI/依赖组。
- 未在该快照中发现 sound_split_chat_man_1/2 或 sound_split_chat_woman_1/2。
- 未发现 sound_split_bgm_3。
- 输出.txt 中未发现 .resource 或 .hash sidecar 记录。
- QuickChatVoiceCfg.pbbin.mina 路径仍在同一设备缓存快照中明确列出。

## 关键结论

- 用户设备确实缓存了部分 MiniGame AssetBundle，且其中包括聊天 UI Bundle；这可用于验证 Catalog/BundleDeps 与实际缓存文件名。
- 当前快照没有四个 split-chat 音频 Bundle，也没有 BGM Bundle；但这是该文件列表的快照范围，不代表设备从未缓存或其他目录绝对不存在。
- 现有清单中没有 .resource sidecar，后续若拉取 AssetBundle 还需检查是否有配套资源文件或 Bundle 内嵌资源。

## 新增文件

- DDZ_Device_Cached_Bundle_Catalog_Crosswalk.csv：18 个设备缓存 Bundle 与 Catalog/BundleDeps 对照。
- Extract_QuickChat_And_Cached_Bundles_From_Device.bat：批量提取两个配置文件、18 个已列出 Bundle，并额外查找四个 split-chat 目标。
- Stage169_阶段报告.md。

## 进度估算

- 设备缓存快照 Bundle 清点与 Catalog/BundleDeps 交叉：**100%**。
- split-chat 二进制获取：**40%**（当前快照未列出目标文件）。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 运行 ADB 提取脚本，上传 QuickChatVoiceCfg、UIGameDecorationCfg3D 和缓存 Bundle 文件。
2. 检查设备是否在其他缓存子目录保存四个 split-chat Bundle 或对应 .resource 文件。
3. 获取四个 split-chat Bundle 二进制并解析 Container/AudioClip。
4. 获取 native launcher/ServiceDownload/WX Provider 的真实下载 URL。
5. 将其余 cached dialect_package ZIP 纳入 SHA256 Master Manifest。
