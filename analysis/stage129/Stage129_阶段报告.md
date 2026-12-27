# Stage129：AssetBundle m_Container -> AudioClip 正式对象映射

## 解析对象

- 输入 Bundle：`sound_split_bgm_3_group_assets_all_bc8bd838ba74433fd6ad8eac55f990d7.bundle`
- SerializedFile：Unity 2022.3.61t4 / v22；CAB `CAB-71a1d0c5f5a66196991e6a7f0696dd30`。
- AssetBundle 对象：ClassID 142，PathID 1，对象大小 4620 bytes。
- AssetBundle 内部名称：`7491e9ae2dba37b96288024f8f26df8f.bundle`。
- `m_PreloadTable`：112 项；`m_Container`：112 项。

## 解析结果

- 从每个 AudioClip 对象的 PathID 在 AssetBundle 对象中定位其两处引用：一处来自 PreloadTable，一处来自 Container AssetInfo。
- 112/112 个 AudioClip 均在 Container 中找到一条对应记录；112/112 个 Container 记录的 PPtr `fileID=0`，PathID 与 AudioClip 对象表完全一致。
- 112/112 个记录的 `preloadIndex` 均能回指 PreloadTable 对应项；`preloadSize=1`，无引用缺失或错配。
- Container key 与 AudioClip 名称、对象 PathID、资源 offset/size 已建立逐条关系；映射错误：0。
- 这些 Container key 多为短字符串/十六进制样式（如 `c3`、`55`、`333`、`73`、`f`），应保留为原始内部 key；目前没有证据证明它们等同于用户可见资源路径或 Catalog Address。

## 新增文件

- `DDZ_BGM_AssetBundle_Container_AudioClip_Mapping.csv`：112 条逐对象映射，含 Container key、AudioClip 名称、PathID、PreloadIndex、资源偏移/长度和校验状态。

## 边界

- 该映射只针对本 BGM Bundle 的 AssetBundle 对象；尚未推广到其他 Bundle。
- Container key 与 Catalog Key / Addressables InternalId 的关系仍待 Catalog 全局索引解码验证。
- 本阶段不改变 Stage127 已导出的 MP3 文件，不重复导出音频。

## 进度估算

- 音频地址与 Bundle 映射子任务：约 **70%**（工程范围加权估算；不是运行时等价率或交付完成率）。
- 斗地主深度还原工程总体：约 **81%**（工程范围加权估算；不是运行时等价率或最终交付完成率）。

## 未完成事项

1. 对其余 5 个玩法音频 Bundle 及后续音频 Bundle 恢复 AssetBundle m_Container 映射。
2. 将 Container key 与 Catalog Key、InternalId、Provider 和依赖表进行交叉关联。
3. 全局 SHA-256 去重 Stage127 112 个片段、Stage128 95 个片段和既有 19,977 个音频文件。
4. 更新统一 Master Manifest 并补齐 QuickChat / 动态 BGM 运行时 URL。
