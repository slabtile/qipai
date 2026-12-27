# Stage125 Catalog / BGM Bundle 阶段报告

## 本阶段实际完成

1. 从 GitHub 仓库读取 Catalog 原始二进制（Git blob SHA: `d4a5a449bf871c73c430d3d8dbc3cd62e04f0ee3`，长度 12,775,141 bytes），完成 Base64 解码及可打印字符串索引扫描。
2. 确认头部字段：Magic `0x66C4D24A`、版本字段 `1`、后续头字段 `0x24`。该 Magic 与 Unity Addressables 常见标准二进制 Catalog Magic `0x0DE38942` 不同，因此本阶段不把它误判为标准 BinaryStorageBuffer Catalog。
3. 从 Catalog 中恢复出 **2985 个去重 Bundle 文件名**，其中按文件名关键字筛出的音频相关候选 **58 个**；恢复出 **3488 个去重音频路径字符串**（包含 .ogg/.mp3/.wav/.m4a/.aac/.wem/.bank 后缀）。
4. 在 Catalog 中定位到目标 BGM Bundle：`sound_split_bgm_3_group_assets_all_bc8bd838ba74433fd6ad8eac55f990d7.bundle`，字符串偏移 1062564。
5. 从 BGM Bundle 完成 UnityFS 块结构解析：UnityFS v8，Unity 版本 `2022.3.61t4`，文件 2,784,676 bytes，23 个 LZ4HC 块；解压后数据区 3,014,246 bytes，包含 `CAB-71a1d0c5f5a66196991e6a7f0696dd30`（25,520 bytes）与对应 `.resource`（2,988,726 bytes）两个节点；CAB 的 SerializedFile 版本字段为 22。该资源载荷仍需完成 SerializedFile 元数据和 AudioClip 对象级解析。

## 本阶段新增索引

- `DDZ_Catalog_BundleName_Index.csv`：Catalog 中可见的 Bundle 文件名及其二进制偏移。
- `DDZ_Catalog_AudioPath_Index.csv`：Catalog 中可见的音频路径及其二进制偏移、粗分类。

## 解析边界与注意事项

- 上述 CSV 是原始二进制可见字符串索引，不等同于已经恢复完整 Key -> InternalId -> Provider -> Dependency 的 Addressables 关系表；不可将字符串扫描命中直接当作最终资源映射。
- 当前 Catalog 的自定义 Magic/头布局尚未完成解码，下一步需继续还原头部偏移表（其中 `0x24` 字段的含义尚未确认）及各索引区结构，验证每个 Key/路径与 Bundle 之间的关系。
- BGM Bundle 的 UnityFS 层已解压并确认节点尺寸；AudioClip 数量、名称、采样率、偏移和长度仍未从 CAB 对象表中提取。
- 194 个历史下载任务无需重跑：仓库下载报告记录 194/194 缓存成功、0 失败，累计提取音频 19,977 个（其中 172 个方言包 19,955 个、22 个直链音频文件 22 个）。

## 进度估算

- 音频地址与 Bundle 映射子任务：约 **55%**（工程范围加权估算；不是运行时等价率或交付完成率）。
- 斗地主深度还原工程总体：约 **79%**（工程范围加权估算；不是运行时等价率或最终交付完成率）。

## 下一阶段未完成事项

1. 解码 Catalog 自定义二进制索引区，恢复真实 Key、InternalId、Provider、依赖和 Bundle 映射。
2. 解析 BGM CAB 的 SerializedFile v22 元数据与 AudioClip 对象，导出独立音频。
3. 对 6 个既有 Bundle 及 BGM Bundle 使用同一对象级解析器提取 AudioClip。
4. 与 19,977 个已有音频文件按 SHA-256 去重，并回填统一 Master Manifest。
5. 从运行时配置补齐 QuickChat 与动态 BGM 的实际下载 URL。
