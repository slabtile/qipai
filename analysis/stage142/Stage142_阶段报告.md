# Stage142 阶段报告：Addressables RuntimePath 构造与 Catalog 下载入口

## 本阶段完成

将 Catalog 中的 `RuntimePath` / `MiniGame|` 锚点与 WXAPKG 中的实际运行时代码交叉验证，重点检查路径初始化、Catalog 下载和 Puffer Hook 的职责边界。

## 源码证据

1. **RuntimePath 平台目录构造**（ModuleBase/game.js）
   - `addressableRuntimePath = Addressables.RuntimePath`
   - `addressableRuntimePlatformPath = addressableRuntimePath + '/' + m`
   - 持久化路径也按相同方式追加 `'/' + m)。
   - `CatalogSdPlatformPath = CatalogSdPath + '/' + m)。
   - 路径初始化之后调用 `Addressables.InitializeAsync())。

2. **Catalog 下载入口**（ModuleJSMinaRoot/game.js）
   - 从 `Addressables.CatalogLocations[0].InternalId` 提取最后一个 `/` 后面的文件名。
   - 本地缓存位置为 `{writablePath}/__GAME_FILE_CACHE/StreamingAssets/aa/{catalogFileName}`。
   - Catalog 网络下载通过 `launcher.downloadCatalog(callback)` 执行。
   - 因此真正的远端 Catalog URL 位于 launcher/native 层，而不是该 JS 片段。

3. **Puffer Hook 的职责**（ModuleJSMinaLiteRoot/game.js）
   - 将 Bundle 名按 `_assets_all_` 截取前缀。
   - 通过 `Ke(prefix)` 加载 BundleDeps 中的 JS 模块依赖。
   - 这条逻辑不是 AssetBundle CDN URL 拼接函数。

4. **Mina 资源适配器**（ModuleGameUpdateMina/game.js）
   - `DownloadGameResImmediate/DontImmediate` 委托 `MinaDownloadHelper.Download`。
   - 当前索引到的适配器代码中，`GetBundleDepBundles()` 返回空数组，`IsDownloadableAB()` 返回 false。
   - 具体下载实现还在 MinaDownloadHelper / native 层。

## 与 Catalog 二进制的关联

- Catalog 中出现 `{UnityEngine.AddressableAssets.Addressables.RuntimePath}`，源码确认它是运行时根路径。
- Catalog 中出现 `MiniGame|`，源码确认运行时存在平台子目录追加逻辑，但当前不能仅凭相似名称认定 `MiniGame|` 就是变量 `m) 的最终值。
- Catalog 中的 `AssetBundleRequestOptions` 和 `IAssetBundleResource` 类型名与 Addressables Bundle Provider 路径一致；仍需解码具体 ProviderId / ProviderData 记录，才能确认每个 Bundle 的下载请求参数。
- 最终 URL 的关键缺口已缩小到 launcher/native 下载层与自定义 WX Provider 的实现。

## 新增文件

- `DDZ_Addressables_RuntimePath_Construction_Evidence.csv`：8 条源码证据与解释边界。
- `Stage142_阶段报告.md`。

## 进度估算

- Addressables RuntimePath / Catalog 下载入口源码还原子任务：**80%**。
- WX Provider / ProviderData / 最终 URL 还原子任务：**55%**。
- 项目总体工程范围加权估算：**92%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 确认运行时变量 `m) 的具体值及其与 Catalog `MiniGame|` 的关系。
2. 解码每条 ResourceLocation 的 ProviderId、InternalId、ProviderData、Dependencies。
3. 找到 `launcher.downloadCatalog` 与 `MinaDownloadHelper.Download` 的 native 实现和 CDN host。
4. 恢复 WXAssetBundleProvider 对 `MiniGame|` 内部标识的解释方式。
5. 获取四个 split-chat Bundle 二进制并完成 AudioClip 对象映射。

## 下一阶段（Stage143）

回到 `ModuleBase/game.js` 的路径初始化逻辑，沿变量 `m)、`CatalogSdPath` 和 `SetMultProjectCatalogInfo` 搜索相邻源码证据；并检查 ModuleJSMinaRoot 的 Catalog InternalId 与本地缓存行为，尝试确定 `MiniGame|` 的实际平台值及 Catalog 内部路径格式。
