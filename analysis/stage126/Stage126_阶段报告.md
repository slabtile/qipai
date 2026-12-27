# Stage126 Catalog Spine 音频 Bundle 映射验证

## 本阶段发现

在 Catalog 头部 `0x24` 之后的 36 组偏移对中，发现一组重复的 16-byte 记录表和路径记录表。对前 36 个记录进行结构读取后，发现 Bundle 名称表与音频路径记录表存在稳定的 **下一索引对应关系**：

- Bundle 记录第 i 项包含 `2dresources_spine_<name>_group_assets_all_<hash>.bundle`。
- 路径记录第 i+1 项包含 `2DResources/Spine/<name>/sound/<audio>.ogg`。
- 对前 35 组进行名称交叉验证：**35/35 组名称一致**。
- 第 0 个路径记录是 `binhaizhilvkaiselin`，对应当前这 36 项 Bundle 名称表之前的上一项；因此本表首尾呈现一位偏移。

这不是对全部 Catalog 的通用映射规则证明，但在这 35 组 Spine 角色音频资源上，路径名和 Bundle 名称的交叉验证结果一致，已形成一份可复核的候选 Bundle -> AudioPath 映射表。

## 新增文件

- `DDZ_Catalog_SpineAudio_BundleMapping.csv`：35 组 Bundle 与角色音频路径候选映射，保留原始索引号和名称一致性标记。

## 限制

- 该映射仅覆盖本组 36 条头部偏移记录中的 35 个配对，不代表整个 Catalog 的 2,985 个 Bundle 已完成映射。
- Bundle hash、CRC、BundleSize、依赖和 Provider 尚未从对应二进制字段中完整恢复。
- 这些路径属于角色 Spine 音频资源，不是新增 BGM Bundle 的 AudioClip 列表。
- 下一步应将同样的记录布局推广到其余 Catalog 分组，并用已知 Bundle 文件名和真实资源内容交叉验证。

## 进度估算

- 音频地址与 Bundle 映射子任务：约 **58%**（工程范围加权估算；不是运行时等价率或交付完成率）。
- 斗地主深度还原工程总体：约 **79%**（工程范围加权估算；不是运行时等价率或最终交付完成率）。

## 未完成事项

1. 解码其余 Catalog 分组的记录表与路径表，恢复所有 Key / InternalId / Provider / Dependency。
2. 从 BGM Bundle 的 CAB SerializedFile v22 中提取 AudioClip 对象。
3. 对 6 个既有音频 Bundle 与新增 BGM Bundle 统一对象级提取。
4. 按 SHA-256 对照 19,977 个现有音频文件，去重并回填 Master Manifest。
5. 补齐 QuickChat 与动态 BGM 的运行时 URL。
