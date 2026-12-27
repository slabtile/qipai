# Stage137 阶段报告：Catalog Provider 字符串与 BundleDeps 前缀交叉映射

## 本阶段完成

1. 对 Catalog 原始二进制重新扫描可打印字符串，核对 Provider 类型、RuntimePath 占位符和四个 split-chat Bundle 字符串。
2. 将 Stage136 的 629 个 BundleDeps key 与 Stage125 的 Catalog BundleName Index 按 `{key}_assets_all_{hash}.bundle` 前缀做精确交叉匹配。
3. 对四个 `sound_split_chat_*` Catalog Bundle 单独检查是否存在对应 BundleDeps key。

## 交叉映射结果

- BundleDeps keys：629。
- 精确匹配到 Catalog BundleName 的 key：621。
- 未匹配 key：8。
- 含 chat 的 BundleDeps key 中，匹配到 Catalog BundleName 的数量：7/7。
- Catalog split-chat Bundle：4 个；全部未匹配 BundleDeps key。

## Provider 证据

Catalog 字符串区包含：
- `AddressablesMainContentCatalog`。
- Unity 标准 Provider：`InstanceProvider`、`SceneProvider`、`AssetBundleProvider`、`AtlasSpriteProvider`、`BundledAssetProvider`。
- 微信小游戏自定义 Provider：`WXAssetBundleProvider`、`WXBundledAssetProvider`。
- Provider 数据类型：`AssetBundleRequestOptions`、`IAssetBundleResource`。
- RuntimePath 占位符：`{UnityEngine.AddressableAssets.Addressables.RuntimePath}`。

Catalog 全文件可打印字符串扫描未发现任何包含 `http://` 或 `https://` 的字符串。因此该 Catalog 不直接暴露可复制的 HTTP 下载 URL；真实 InternalId 可能使用运行时占位符、相对路径或 Provider 内部拼接，必须继续解码结构/ProviderData 才能确认。

## 关键结论

- BundleDeps 与 Catalog BundleName 之间存在可精确验证的前缀映射；聊天 UI group 的 BundleDeps key 可与 Catalog 同名 group bundle 关联。
- 这并不构成音频资源映射。四个 split-chat Bundle 的前缀分别是 `sound_split_chat_man_1`、`sound_split_chat_man_2`、`sound_split_chat_woman_1`、`sound_split_chat_woman_2`，而 BundleDeps 中没有相应 key。
- 不应把 `commonui_chat_group` / `ingamechat_group` 等 UI 依赖组误认成 split-chat 音频 Bundle。
- Catalog 的 Provider 类型已确认，但其自定义头布局、InternalId 和 AssetBundleRequestOptions 的实际数据关系仍未解码。

## 新增文件

- `DDZ_BundleDeps_Catalog_BundleName_Crosswalk.csv`：629 个 key 的精确前缀交叉表。
- `DDZ_SplitChat_BundleDeps_Negative_Crosswalk.csv`：4 个 split-chat Bundle 的无匹配证据。
- `DDZ_Catalog_Provider_String_Inventory.csv`：11 条 Provider/RuntimePath 字符串证据。
- `Stage137_阶段报告.md`。

## 进度估算

- BundleDeps → Catalog BundleName 前缀映射子任务：**100%**（仅指可见前缀交叉表，不代表完整 InternalId/Provider/URL 映射）。
- Catalog Provider/URL 定位子任务：**35%**。
- 项目总体工程范围加权估算：**90%**（不是运行时等价率，也不是交付完成率）。

## 未完成事项

1. 解码自定义 Catalog 头部与各索引区，恢复 Key、InternalId、ProviderData、Dependencies 的完整关系。
2. 解析 `WXAssetBundleProvider` / `WXBundledAssetProvider` 与 `AssetBundleRequestOptions` 的字段及运行时 URL 解析逻辑。
3. 获取四个 split-chat Bundle 二进制，完成对象级 AudioClip 映射。
4. 恢复 QuickChatVoiceCfg 和 UIGameDecorationCfg3D 的实际 pbbin 数据，完成配置 ID 到文件 URL 的映射。
5. 解包 `语音.zip` 内部两个嵌套 ZIP，并对比已有方言包文件内容。

## 下一阶段（Stage138）

优先分析 Catalog 自定义二进制头部和 ProviderData 区域，确定字符串索引、BundleName、InternalId、依赖索引之间的偏移关系；同时保留已确认的前缀交叉表，避免重复字符串扫描。
