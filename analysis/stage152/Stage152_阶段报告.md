# Stage152 阶段报告：BGM Container Chat_N 与 Catalog OGG 路径 ID 交叉

## 本阶段完成

把 Stage147 恢复的 112 条 BGM AssetBundle Container 映射，与 Stage131 的 380 条 Catalog Chat_N OGG 路径索引按 Chat 数字 ID 进行交叉。

## 统计

- BGM Container 总数：112。
- BGM Container 中 Chat_N 音频：96。
- BGM Container 中不同 Chat ID：17。
- 具有相同数字 ID 的 Catalog OGG 路径的 BGM Chat_N 记录：96/96。
- 命中 Catalog 路径的不同 Chat ID：17/17。
- Catalog Chat_N 路径记录：380。
- Catalog 不同 Chat ID：90。

## 结果解释

- BGM Bundle 中的 Chat_N MP3 与 Catalog 中的 Chat_N OGG 存在可按数字 ID 对齐的名字集合。
- 某些 Chat ID 对应多个 Catalog 路径，例如根目录 Chat_N.ogg、Sound/Man/Chat_N.ogg、Sound/Woman/Chat_N.ogg 或其他方言目录。
- BGM Container key（如 03、0a、1c 等）与 Chat_N 数字 ID 并不相同；必须通过 Container 表中的 PathID 才能映射到实际 AudioClip 名称。
- 这只能证明资源名/数字 ID 层面的交叉，不证明 MP3 与 OGG 是同一音频、同一声线或同一个运行时资源记录。

## 对 split-chat 还原的价值

Stage147 已证明 AssetBundle Container key → PathID → AudioClip → resource bytes 的结构。Stage152 进一步证明 BGM Container 中的 Chat_N 命名可与 Catalog OGG Chat ID 对齐，为后续 QuickChatVoiceCfg 的 soundID 映射提供了可复用的核对维度。

但四个 split-chat Bundle 仍缺少二进制，不能直接将 BGM MP3 Container key 当作 split-chat Bundle 的 Container key。

## 新增文件

- DDZ_BGM_Container_To_Catalog_ChatPath_Crosswalk.csv：112 条 BGM Container 到 Catalog Chat_N 路径的 ID 交叉。
- DDZ_BGM_Container_Catalog_ChatPath_Coverage.csv：覆盖统计和范围说明。
- Stage152_阶段报告.md。

## 进度估算

- BGM Container → Catalog Chat ID 名称层交叉子任务：**100%**（仅数字 ID/路径名交叉）。
- QuickChatVoiceCfg ID → split-chat Container key 绑定子任务：**45%**。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 恢复 QuickChatVoiceCfg 的实际配置内容，读取 soundID、voice type、dialect Item ID 与资源 key。
2. 获取四个 split-chat Bundle 二进制，恢复其 Container key、PathID 和 AudioClip。
3. 确认 BGM MP3 Chat_N 与 Catalog OGG Chat_N 的关系，不能仅凭数字相同推断音频相同。
4. 恢复 WX Provider / native launcher 的实际 URL 组合和下载路径。
5. 解开语音.zip 嵌套方言包并完成文件级哈希去重。

## 下一阶段（Stage153）

优先继续解析 QuickChatVoiceCfg 的 Protobuf 结构与可用配置来源，结合 Stage152 的 Chat ID 覆盖表，筛选能够恢复 soundID → 资源路径的配置片段；对尚无二进制或 pbbin 实体的记录明确标记为待采集。
