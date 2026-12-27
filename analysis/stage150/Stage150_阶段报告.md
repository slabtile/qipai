# Stage150 阶段报告：QuickChat 音频本地解析链与下载 API 边界

## 本阶段完成

扩大检索 51 个 WXAPKG 的运行时关键词索引，发现 Framework、ModuleBase、ModuleOutGame、ModuleGameUpdateMina、ModuleJSMinaRoot 和 Common 模块之间的音频加载与下载职责边界。

## 还原出的音频加载链

1. **Framework / AdaptiveAssetLoader**
   - 如果本地文件存在，直接调用 AssetRefManager.LoadAudioClipAsync。
   - 如果本地文件不存在，则调用 Addressables.LoadAudioClipAsync。
   - 说明同一个音频 key 可以走本地包路径，也可以走 Addressables。

2. **ModuleBase / SoundUtils.ResolvePlayablePath**
   - 先检查候选本地路径。
   - 再检查 ServiceDownload.GetFullPackagesFilePath(ToLooseFilePath(path))。
   - 再尝试把路径后缀改为 .bytes，并通过 Addressables.ResourceLocators.Locate 探测。
   - 没有可播放路径时返回空，并记录 Chat_/Dialect_Package 路径诊断。

3. **QuickChat 方言语音路径**
   - GetQuickChatDetailPaths 根据 soundID 生成：
     Sound/{Dialect_Package目录}/Chat_{soundID}.ogg
   - 如果没有本地路径且允许下载，会调用 DownloadDialect。
   - ModuleOutGame.TryCatAudioPath 也使用相同的 Dialect_Package/Chat_N.ogg 路径规则。

4. **下载 API 边界**
   - MinaDownloadHelper 的 JS 适配器调用 CS.DownloadFile('', '', totalSize, ...)，URL 和目标路径均为空，属于占位/委托实现，不能据此恢复 CDN URL。
   - Catalog 下载由 launcher.downloadCatalog 执行，真正 URL 在 native/launcher 层。
   - Common 模块存在 wx.downloadFile({url,filePath}) 的 CDN effect 下载流程，但没有证据证明它负责 Addressables AssetBundle。

## 重要结论

- QuickChat 不只有一种音频来源：本地 OGG 方言包、ServiceDownload 管理的本地包路径，以及 Addressables AudioClip 都可能参与。
- Chat_N.ogg 路径的生成规则已经由 ModuleBase 和 ModuleOutGame 两处代码互相印证。
- Addressables fallback 是通过 key 定位资源，而不是在这些 JS 方法中拼接 URL。
- 当前真正的 URL 缺口位于 native/launcher/ServiceDownload 层，而不是 Puffer Hook 或 QuickChat 路径生成函数。

## 新增文件

- DDZ_QuickChat_LocalPath_Resolution_Evidence.csv：8 条跨模块代码证据与职责边界。
- Stage150_阶段报告.md。

## 进度估算

- QuickChat 音频本地路径/Addressables fallback 还原子任务：**85%**。
- Native 下载 URL / CDN 入口还原子任务：**40%**。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 恢复 DownloadDialect 与 ServiceDownload 的真实下载实现、目录规则和 URL 来源。
2. 获取 DDZPath.GetPath(4,13) 的返回值，确定平台路径变量 m。
3. 找到 launcher.downloadCatalog 的 native 实现。
4. 找到四个 split-chat Bundle 的二进制与真实 CDN URL。
5. 将 QuickChatVoiceCfg 的真实 ID/方言 Item ID 与 Bundle Container key 对接。

## 下一阶段（Stage151）

优先沿 ModuleBase 的 DownloadDialect、ServiceDownload 和 SoundUtils 路径继续检索；同时检查 Framework 的 Addressables loader 与 Common 的 CDN effect downloader 是否共用同一个底层下载桥。若共用，进一步定位 wx.downloadFile 的 URL 参数来源与缓存目标路径。
