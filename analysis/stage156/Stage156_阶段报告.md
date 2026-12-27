# Stage156 阶段报告：语音.zip 内嵌男女 OGG 包逐文件 CRC 与 Catalog 路径核验

## 本阶段完成

实际解压语音.zip 中的两个嵌套 ZIP，并与仓库中单独上传的 manhuangyouxinan_Dialect_Package.zip、manhuangyouxinv_Dialect_Package.zip 逐文件比较；同时与 Stage131 Catalog VoicePath Inventory 做精确路径匹配。

## 嵌套包结构

- 语音.zip 内嵌 HumanFemale_Dialect_Package.zip：16 个 ZIP 条目，其中 14 个 OGG。
- 语音.zip 内嵌 HumanMale_Dialect_Package.zip：16 个 ZIP 条目，其中 14 个 OGG。
- 28 个 OGG 的 ZIP CRC32 全部通过实际解压内容重新计算验证。
- 28/28 个 OGG 路径均与 Catalog VoicePath Inventory 精确匹配。

## 与单独上传的 95-OGG 方言包比较

- 每个嵌套包中有 7 个文件名在单独上传的 95-OGG 包中也存在。
- 这 14 个同名文件的 CRC32 全部不同，文件大小也不同，不能视为相同音频或重复文件。
- 嵌套包中的 Chat_401.ogg 至 Chat_407.ogg 共 7 个文件/性别，在对应单独上传的方言包中没有同名文件。
- 因此语音.zip 中的 HumanMale/HumanFemale 包不是 manhuangyouxinan/manhuangyouxinv 包的重复副本。

## 关键意义

1. 语音.zip 内嵌的 28 个 OGG 是真实有效、CRC 已验证且 Catalog 路径完全对应的资源。
2. 同名 Chat_1/2/6/7/8/9/10 文件不能只按文件名去重；同名但 CRC 不同意味着它们是不同音频内容。
3. Chat_401–407 是单独上传的 95-OGG 包中缺失的一组重要资源，应保留并单独索引。
4. 后续主清单必须以文件内容哈希/CRC 和完整资源路径区分版本，不能按 basename 覆盖。

## 新增文件

- DDZ_Nested_VoiceZip_OGG_CRC_Catalog_Crosswalk.csv：28 个 OGG 的大小、CRC、Catalog 偏移及单独方言包同名比较。
- DDZ_Nested_VoiceZip_Comparison_Summary.csv：嵌套包、路径匹配、CRC 和差异统计。
- Stage156_阶段报告.md。

## 进度估算

- 语音.zip 嵌套包解压与 Catalog 路径验证子任务：**100%**。
- 男女方言包同名资源内容去重子任务：**100%**（针对这 28 个嵌套 OGG 与两份单独 ZIP 的比较）。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 对单独上传的 95-OGG 方言包做完整逐文件内容哈希清单，避免仅按 basename 去重。
2. 确认语音.zip 嵌套 HumanMale/HumanFemale 包的运行时使用场景与 QuickChatVoiceCfg 的 Item/SoundID 对应。
3. 获取 QuickChatVoiceCfg.pbbin.mina 与 UIGameDecorationCfg3D.pbbin.app3d 原始配置。
4. 获取四个 split-chat Bundle 二进制，复用 UnityFS/SerializedFile/Container 解析器。
5. 恢复 native Addressables 下载 URL。

## 下一阶段（Stage157）

将语音.zip 的 28 个 OGG 与单独 95-OGG 包建立统一内容哈希 Master Manifest，逐文件按路径、大小、CRC32/SHA256 分类；并把 Chat_401–407 缺失组和同名不同内容组作为独立资源版本保留。
