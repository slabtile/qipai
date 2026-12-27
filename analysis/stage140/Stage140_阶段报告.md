# Stage140 阶段报告：split-chat Bundle 记录的共享引用追踪

## 本阶段完成

对四个 split-chat Bundle 及 BGM 对照项，沿 Catalog 序列化记录中的偏移值读取目标位置，并比较五条记录的引用一致性。

## 发现

五条记录均出现相同的引用目标：
- `448527`：落在 Catalog BundleName/记录区域内部；目标处不是独立 URL，而是另一条相邻记录的二进制字段及名称长度/BundleName 内容。
- `448282`：目标处以 `MiniGame|` 开始，后续包含序列化字段。
- `448222`：目标处以 `{UnityEngine.AddressableAssets.Addressables.RuntimePath}` 开始。

四个 split-chat 与 BGM 对照记录的这三个引用偏移完全相同；记录本身的前置锚点偏移则分别为：
- `sound_split_bgm_3…bc8bd838ba74433fd6ad8eac55f990d7.bundle`: 1062524
- `sound_split_chat_man_1…53a2207be19bcf53c2cdd5467277e9d7.bundle`: 1062718
- `sound_split_chat_man_2…09f6497cfe6e6bd01353713a6868867e.bundle`: 1062917
- `sound_split_chat_woman_1…9b0e17a82485ac164935cebcc96c5e2b.bundle`: 1063116
- `sound_split_chat_woman_2…835e79ec1da4304f2a913de33e5048ef.bundle`: 1063317

## 当前能确认的结论

1. split-chat Bundle 记录并非只有孤立的名称字符串；其记录包含可追踪的偏移引用。
2. 四个聊天音频 Bundle 与 BGM Bundle 共享同一组 Catalog 引用目标，说明它们使用相同的序列化路由/资源定位上下文。
3. 引用目标之一明确含 Addressables RuntimePath 占位符，另一个以 `MiniGame|` 开始；这为后续还原 InternalId 组成提供了直接证据。
4. `448527` 位于 BundleName 记录区域，不能简单解释成下载 URL 或 Provider 类名。

## 仍不能确认

- `MiniGame|` 后面的完整字段语义。
- 32 位十六进制 token 是否为 MD5、内容哈希或缓存标识。
- `448527` 的确切类型以及为什么它被五条 Bundle 记录共同引用。
- RuntimePath 占位符最终如何与 CDN Host、平台路径和 Bundle 文件名组合。

## 新增文件

- `DDZ_Catalog_SplitChat_Reference_Target_Probe.csv`：四个 split-chat + BGM 对照的共享引用偏移与目标观察。
- `Stage140_阶段报告.md`。

## 进度估算

- split-chat Catalog 记录偏移追踪子任务：**65%**。
- InternalId / ProviderData / 下载 URL 还原子任务：**45%**。
- 项目总体工程范围加权估算：**91%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 解析 `MiniGame|` 后面的序列化数据，确定其后缀字段与路径拼接规则。
2. 解码 `448527` 所在的记录表，解释共享引用。
3. 确定 32 位十六进制 token 的语义，并与资源实际文件哈希对照。
4. 追踪 WXAssetBundleProvider 对 RuntimePath 与 InternalId 的处理。
5. 获取四个 split-chat Bundle 二进制并完成 AudioClip 对象映射。

## 下一阶段（Stage141）

继续解码 `448282` 开始的 `MiniGame|` 记录和 `448222` 的 RuntimePath 字符串表，沿其中的偏移引用恢复完整 InternalId 模板；并分析 `448527` 邻接记录结构，避免仅凭字符串相邻关系推断字段语义。
