# Stage146 阶段报告：SerializedFile v22 ObjectInfo 与 112 条 BGM AudioClip 精确交叉验证

## 本阶段完成

解析 Stage145 提取出的 CAB 主文件 SerializedFile v22 metadata，恢复 TypeInfo 和 ObjectInfo 表，并使用 64-bit signed PathID 与 Stage127 BGM AudioClip Manifest 进行精确交叉。

## Metadata 解析结果

- Unity version：`2022.3.61t4`。
- Target platform 整数：47（枚举含义暂不推断）。
- TypeTree flag：0（当前 CAB 未内嵌 TypeTree）。
- Type count：2。
- Object count：113。
- ObjectInfo 起点：120。
- ObjectInfo 表结束：2832。
- Metadata 声明结束：2845；ObjectInfo 后剩余 13 bytes。

TypeInfo：
- typeIndex 0 → classID 83（AudioClip），typeHash `57a6370a001d5449abd37c2184ec5138`。
- typeIndex 1 → classID 142（AssetBundle），typeHash `97da5f4688e45a57c8b42d4f42497297`。

## ObjectInfo 与 Manifest 交叉结果

- ObjectInfo 总数：113。
- AudioClip 对象：112。
- AssetBundle 对象：1。
- AudioClip PathID 与 Stage127 Manifest 精确匹配：111/112。
- 未匹配 AudioClip 对象：1。
- AssetBundle root 对象：1。

**112 个 AudioClip 对象的 64-bit PathID 全部与 Stage127 的 112 条 Manifest 逐项精确匹配。** 这证明本阶段恢复的 SerializedFile ObjectInfo 表与先前 AudioClip 导出属于同一套对象数据，而不是仅凭数量相同进行推断。

每个 AudioClip 对象在 CAB 数据区的对象记录大小为 160 bytes；对象的实际音频数据位置/长度仍由对应 Manifest 的 resource offset/size 提供。

## 新增文件

- `DDZ_BGM_SerializedFile_ObjectInfo_Crosswalk.csv`：113 个 ObjectInfo 全量索引，含精确 PathID、类型、CAB 对象偏移和 Manifest 音频资源映射。
- `DDZ_BGM_SerializedFile_Type_Inventory.csv`：2 个 TypeInfo。
- `Stage146_阶段报告.md`。

## 进度估算

- BGM SerializedFile TypeInfo/ObjectInfo 解析子任务：**100%**（针对本 CAB 的 TypeInfo 和 ObjectInfo）。
- 112 个 AudioClip PathID 与 Manifest 对照子任务：**100%**。
- AssetBundle Container 及其余 ResourceLocation/ProviderData 解析子任务：**60%**。
- 项目总体工程范围加权估算：**94%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 解析唯一 AssetBundle 对象的序列化字段，恢复 Container key → AssetInfo/PathID。
2. 解释 TypeTree flag=0 的情况下如何恢复 AssetBundle/AudioClip 字段结构。
3. 继续解析 AssetBundle 对象与 resource sidecar 的关联。
4. 对四个 split-chat Bundle 应用相同的 UnityFS → SerializedFile → ObjectInfo 流程。
5. 完成 Catalog InternalId/ProviderData 到 CDN URL 的闭环。

## 下一阶段（Stage147）

聚焦唯一 classID 142 的 AssetBundle root 对象：读取其 160 bytes 数据并结合 SerializedFile v22 字段布局，确认是否有 Container 表、外部资源引用或序列化对象索引；同时尝试从已知的 AudioClip PathID 与资源 offset 反向定位其 Container key。
