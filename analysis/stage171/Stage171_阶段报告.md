# Stage171 阶段报告：全缓存目录搜索与自动提取脚本增强

## 本阶段完成

根据资料库设备快照，发现 18 个已缓存 Bundle（全部能在 Catalog 中精确定位，其中 13 个同时出现在 BundleDeps key 中）。为避免只检查单一 MiniGame 子目录，新增 PowerShell 脚本扫描整个 wxanewfiles 缓存树。

## 脚本新增能力

- 全缓存树查找 QuickChatVoiceCfg.pbbin.mina、UIGameDecorationCfg3D.pbbin.app3d 及 MD5 sidecar。
- 全缓存树枚举 .bundle、.resource、.hash 文件。
- 全缓存树专门搜索 sound_split_chat_*.bundle。
- 自动拉取找到的配置文件、split-chat Bundle 和快照中 18 个已知 Bundle。
- 对拉取结果计算 SHA256，生成 Device_Cache_SHA256_Manifest.csv。
- 不执行网络下载，只使用 ADB 从本机设备读取现有缓存。

## 当前已知设备快照

- 18 个 Bundle 文件名全部在 Catalog BundleName Index 中精确命中。
- 18 个 Catalog 相邻 Token 全部可定位，可生成候选 AssetBundle m_Name。
- 其中 13 个 key 同时存在于 BundleDeps.json。
- 该快照中没有 split-chat Bundle、BGM Bundle 或 .resource/.hash sidecar；脚本将重新扫描整个缓存树，避免把旧快照误当成完整目录。

## 新增文件

- Collect_DDZ_Device_Cache.ps1：全缓存目录扫描、拉取与 SHA256 清单生成脚本。
- Stage171_阶段报告.md。

## 进度估算

- 设备缓存采集脚本：**100%**。
- 18 个缓存 Bundle 的 Catalog Token 候选映射：**100%**（二进制 m_Name 尚待验证）。
- split-chat 二进制实际获取：**40%**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 运行 Collect_DDZ_Device_Cache.ps1 并上传输出目录中的配置与 Bundle 文件。
2. 对 18 个 Bundle 验证 m_Name 候选和 Catalog Token 的对应关系。
3. 检查全缓存树是否存在四个 split-chat Bundle。
4. 解码 QuickChatVoiceCfg 与 UIGameDecorationCfg3D 原始 pbbin。
5. 恢复 native URL 解析与 172 个方言包的完整 SHA256 入库。
