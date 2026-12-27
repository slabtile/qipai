# Stage141 阶段报告：MiniGame InternalId 候选块与 ProviderData 类型锚点

## 本阶段完成

沿 Stage140 确认的偏移继续读取 Catalog 原始字节，解出 `448222` 起始的 RuntimePath 字符串区，以及紧随其后的 `MiniGame|` 序列化块；同时把该区域与 Provider 类型表和 ProviderData 类型字符串对照。

## 新确认的结构锚点

| 偏移 | 内容 | 观察 |
|---:|---|---|
| 447723 | `UnityEngine.ResourceManagement.ResourceProviders.WXAssetBundleProvider` | 自定义 AssetBundle Provider 类型名 |
| 447772 | `WXAssetBundleProvider` | 简短类型名，后接程序集身份信息 |
| 447943 | `UnityEngine.ResourceManagement.ResourceProviders.WXBundledAssetProvider` | 自定义 BundledAsset Provider 类型名 |
| 447992 | `WXBundledAssetProvider` | 简短类型名 |
| 448222 | `{UnityEngine.AddressableAssets.Addressables.RuntimePath}` | RuntimePath 占位符 |
| 448278 | 长度 8 | 后接 `MiniGame|` |
| 448282 | `MiniGame|` | InternalId 前缀候选 |
| 448290 | 数值 448124 | 指向 BundleName 字符串表内偏移 |
| 448330 | 长度 32 | 后接 32 字符十六进制 Token |
| 448334 | `6bcbf2d7c4c3567fb99b38ce6835d17c` | 共享路由块中的 Token 候选 |
| 448366 | 2097152 | 2 MiB 数值字段，语义未定 |
| 448394 | 长度 25 | 后接 `AssetBundleRequestOptions` |
| 448398 | `AssetBundleRequestOptions` | ProviderData 类型名 |
| 448471 | 长度 20 | 后接 `IAssetBundleResource` |
| 448475 | `IAssetBundleResource` | Provider 资源接口名 |

## 关键解释边界

- Catalog 确实同时包含自定义 WX Provider 类型、RuntimePath 占位符、`MiniGame|` 字符串、AssetBundleRequestOptions 类型和 IAssetBundleResource 接口名。
- `MiniGame|` 后方的序列化内容包含一个指向 BundleName 区域的偏移，以及一个 32 字符 Token；这使其成为 InternalId/资源路由块的强候选。
- 但尚不能确认该 Token 的具体语义，也不能把 `MiniGame|` 直接拼接成可用 URL。
- 2097152 是原始数值字段，暂不将其解释为 Bundle 下载大小或缓存上限。
- Provider 类型注册表与 ProviderData 类型字符串已定位，但尚未完整恢复二者在每条 ResourceLocation 记录中的索引关系。

## 新增文件

- `DDZ_Catalog_InternalId_ProviderData_Anchor_Probe.csv`：16 条 Provider、RuntimePath、MiniGame 和 ProviderData 结构锚点。
- `Stage141_阶段报告.md`。

## 进度估算

- Catalog RuntimePath / MiniGame 路由块定位子任务：**70%**。
- WX Provider / ProviderData 关联还原子任务：**50%**。
- 项目总体工程范围加权估算：**92%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 解析 `MiniGame|` 块的完整对象/字段布局。
2. 解释 `448290 → 448124` 的 BundleName 偏移引用，以及为何它与 split-chat 记录共享该路由上下文。
3. 恢复 ResourceLocation 的 ProviderId、InternalId、ProviderData、Dependencies 索引。
4. 追踪 WXAssetBundleProvider 的运行时 URL 组合、CDN host、缓存和下载行为。
5. 获取四个 split-chat Bundle 二进制，完成 AudioClip 对象级映射。

## 下一阶段（Stage142）

继续对 `MiniGame|` 记录中的偏移数组与 ProviderData 类型引用做结构化解析；重点确认 `AssetBundleRequestOptions` 记录的字段边界、数值含义，以及 `WXAssetBundleProvider` 对应的 ProviderId。
