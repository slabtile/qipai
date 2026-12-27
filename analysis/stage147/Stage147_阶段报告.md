# Stage147 阶段报告：AssetBundle m_Container 与 112 个 AudioClip 的完整映射

## 本阶段完成

定位真正的 AssetBundle 对象（ObjectInfo index 56，PathID 1，classID 142），并按其序列化布局解析 m_Name、m_PreloadTable 与 m_Container。

## AssetBundle 对象结构

- CAB 对象偏移：11864。
- 对象长度：4,620 bytes。
- m_Name：7491e9ae2dba37b96288024f8f26df8f.bundle。
- m_PreloadTable：112 项。
- m_Container：112 项。
- Container 解析结束偏移：4532 / 4,620。
- Container key 唯一值：112/112。

## 完整映射验证

- m_PreloadTable PathID 与 Stage127 AudioClip Manifest 匹配：112/112。
- m_Container AssetInfo PathID 与 Stage127 AudioClip Manifest 匹配：112/112。
- 每条 Container 的 preloadSize 均为 1：是。
- 每条 Container 的 preloadIndex 均落在 112 项 PreloadTable 范围内：是。
- 全部 Container PPtr 的 fileID 均为 0：是。

**112 个 Container key 全部成功映射到 Stage127 的 112 个 AudioClip 对象，并恢复其音频资源文件名、resource offset、size 和 duration。** 这完成了从 AssetBundle Container → PathID → AudioClip → .resource 数据区的闭环。

## 关键新发现

AssetBundle 对象的 m_Name 是 7491e9ae2dba37b96288024f8f26df8f.bundle，与 Stage139/143 在 Catalog 对应 BGM Bundle 记录后发现的相邻 32 位 Token 完全一致，且附加 .bundle 后就是 AssetBundle 对象名称。

这解释了为什么该 Token 不等于 Bundle 文件原始 MD5：它是 AssetBundle 自身内部名称标识。

## 新增文件

- DDZ_BGM_AssetBundle_Container_Crosswalk.csv：112 条 Container key → PathID → AudioClip → resource offset/size/duration。
- DDZ_BGM_AssetBundle_PreloadTable.csv：112 条 preload PPtr → AudioClip PathID 映射。
- Stage147_阶段报告.md。

## 进度估算

- BGM AssetBundle Container / PreloadTable 解析子任务：**100%**。
- Catalog Token → AssetBundle m_Name 语义验证子任务：**100%（BGM 对照项）**。
- split-chat 资源同类解析与 URL 还原子任务：**60%**。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 对四个 split-chat Catalog 记录，验证其相邻 Token 是否分别对应真实 AssetBundle m_Name。
2. 找到四个 split-chat Bundle 二进制，复用 Stage144–147 的 UnityFS/SerializedFile/Container 解析流程。
3. 解码 WXAssetBundleProvider 对 MiniGame| 与 RuntimePath 的具体 URL 组合规则。
4. 继续恢复 QuickChatVoiceCfg 的实际配置内容并连接 Chat ID → Container key → AudioClip → resource bytes。
5. 检查所有已有音频资源的哈希与重复项，生成最终主清单。

## 下一阶段（Stage148）

将 Stage147 已验证的 BGM 内部名称规则应用到四个 split-chat Bundle 的 Catalog 记录：提取其候选内部名称 {adjacentToken}.bundle，在 Catalog/归档/下载缓存索引中查找同名引用；同时校验是否存在对应的 Container/资源清单，明确哪些仍需获取二进制才能确认。
