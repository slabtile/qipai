# Stage163 阶段报告：BGM AudioClip 名称与 Catalog VoicePath 统一交叉

## 本阶段完成

将 Stage147 的 112 条 BGM AssetBundle Container/AudioClip 记录与 Stage131 的 1,238 条 Catalog VoicePath 按文件 basename 进行全量交叉，覆盖 Chat_N 和非 Chat_N 两类资源。

## 结果统计

- BGM Container AudioClip：112。
- 名称符合 Chat_N：96。
- 与 Catalog VoicePath 存在 basename 匹配：96。
- 不同 Catalog voice basename 命中：17。
- 非 Chat_N BGM clip：16。
- 非 Chat_N 中存在 Catalog basename 命中：0。

## 解释边界

- BGM Container 的 clip_name 与 Catalog OGG 路径 basename 相同，只能证明命名维度重合。
- MP3 与 OGG 的编码、内容和资源记录仍需独立哈希/运行时映射验证。
- BGM Container key 与 clip_name 是两个不同字段，不能直接用 Chat_N 数字代替 Container key。

## 新增文件

- DDZ_BGM_AudioClip_CatalogVoicePath_Basename_Crosswalk.csv：112 条 BGM Clip 与 Catalog VoicePath 的 basename 对照。
- DDZ_BGM_AudioClip_CatalogVoicePath_Summary.csv：匹配数量和边界说明。
- Stage163_阶段报告.md。

## 进度估算

- BGM AudioClip → Catalog VoicePath basename 交叉子任务：**100%**。
- QuickChatID/SoundID/Container key 运行时绑定子任务：**45%**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取 QuickChatVoiceCfg 原始 pbbin，恢复 CQuickChatDetail.SoundID。
2. 获取 UIGameDecorationCfg3D 原始 pbbin，恢复 DialectItemID 到真实包/下载 URL。
3. 获取四个 split-chat Bundle 二进制，恢复其 Container key 与 AudioClip。
4. 恢复 WXAssetBundleProvider/native launcher 的 InternalId → CDN URL。
5. 将所有 172 个缓存方言包纳入 SHA256 Master Manifest。
