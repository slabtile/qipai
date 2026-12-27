# Stage149 阶段报告：下载器资源范围与 split-chat URL 缺口确认

## 本阶段完成

交叉检查 audio_download_report.json、audio_downloader.log、Stage133 WXAPKG 运行时代码索引，以及四个 split-chat Catalog 记录。

## 下载器现状

- 种子 Catalog URL：126。
- 去重后 URL：194。
- 已缓存且校验通过：194。
- 下载失败：0。
- 提取音频文件：19,977。
- 资源类型：172 个 dialect_package、22 个 direct_audio_file。
- URL host 分布：
  - dlied5.qq.com：85。
  - dldir3.qq.com：41。
  - raw.githubusercontent.com：2。
  - hlddz.huanle.qq.com：66。
- 194 条结果中没有 sound_split_chat 字样，也没有 .bundle 结尾的 URL。
- audio_downloader.log 中共提取 126 条 HTTP/HTTPS URL，未发现 split-chat Bundle 名或其 32 位候选内部名称。

## 运行时代码职责边界

- ModuleBase 使用 DDZPath.GetPath(4,13) 获取平台路径变量 m，再构造 RuntimePath + '/' + m、PersistenRuntimePath + '/' + m 和 CatalogSdPath + '/' + m。
- ModuleJSMinaRoot 从 CatalogLocations[0].InternalId 提取 Catalog 文件名，并调用 launcher.downloadCatalog；真实远端 URL 在 launcher/native 层。
- ModuleJSMinaLiteRoot 的 Puffer Hook 仅按 _assets_all_ 截取 JS 模块依赖前缀并加载 BundleDeps，不是 AssetBundle 下载 URL。
- ModuleGameUpdateMina 适配器将下载委托给 MinaDownloadHelper.Download；当前已提取代码没有恢复该 helper 的最终 URL/host 实现。
- 下载器报告自身也明确标注 QuickChat、BGM、Addressables 缺少真实运行时 URL 时会列为待补资源，不会虚报完成。

## 四个 split-chat 缺口

四个 Catalog Token 均已定位，候选 AssetBundle m_Name 分别为 Token + .bundle；但：
- 194 条已缓存下载任务没有任何一条对应这些候选名称。
- downloader log 没有这些 Token 或原始 Bundle 名。
- 当前仓库没有四个 split-chat Bundle 二进制。
- 因此不能从现有下载报告推导其 CDN URL，也不应重复下载已完成的 194 个任务。

## 新增文件

- DDZ_AudioDownloader_Host_Scope_Inventory.csv：四个 host 的 URL 数量和资源范围。
- DDZ_SplitChat_DownloadSource_Gap.csv：四个 split-chat Bundle 的候选内部名称与缺口状态。
- Stage149_阶段报告.md。

## 进度估算

- 已有下载任务范围核验子任务：**100%**（194 条结果分类与 host 统计）。
- split-chat 真实下载来源定位子任务：**35%**。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 从 launcher/native 或 MinaDownloadHelper 实现中恢复真实 Catalog/AssetBundle 下载 URL。
2. 找到 DDZPath.GetPath(4,13) 的具体返回值，确定平台子目录 m。
3. 取得四个 split-chat Bundle 二进制并确认 m_Name、Container、AudioClip 对象。
4. 解码 QuickChatVoiceCfg 实际配置数据，恢复 Chat ID → Container key → AudioClip 的完整映射。
5. 解包语音.zip 内嵌方言 ZIP 并完成哈希去重。

## 下一阶段（Stage150）

继续沿 ModuleBase 的 DDZPath.GetPath(4,13)、SetMultProjectCatalogInfo 和 launcher.downloadCatalog/native bridge 搜索；同时检查当前 51 个 WXAPKG 归档是否有独立的更新/下载模块或接口声明。优先定位实际执行网络请求的 native API，而不是对已完成的音频 ZIP URL 重复下载。
