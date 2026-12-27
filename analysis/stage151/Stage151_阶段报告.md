# Stage151 阶段报告：WXAPKG 下载桥接层与原生实现缺失审计

## 本阶段完成

对 Stage133 的 147 条 WXAPKG 内部文件索引做扩展名统计，并将 Stage150 已定位的下载调用按实现层分类，确认当前归档是否包含可继续反编译的 native 下载实现。

## 归档内容统计

- WXAPKG 内部文件索引记录：147。
- JS：53。
- JSON：35。
- PNG：49。
- JPG：2。
- CUR：1。
- plist：4。
- br：1。
- TXT：2。
- 未发现 DLL、SO、WASM、AssetBundle、PBBIN 或 .bytes 文件。

因此，当前 51 个 WXAPKG 的归档主要包含 JS/JSON/图片等资源，没有包含 Unity C# native bridge 的实现二进制。

## 下载桥接职责矩阵

1. ModuleJSMinaRoot → launcher.downloadCatalog：Catalog 下载委托给 launcher/native。
2. ModuleGameUpdateMina → CS.DownloadFile：当前适配器传入空 URL、空目标路径，是占位/委托接口。
3. ModuleBase → CS.ServiceDownload：负责 FullPackages 路径解析，真实实现不在 JS 归档。
4. ModuleBase → CS.DDZPath.GetPath(4,13)：负责平台路径返回值，真实实现不在 JS 归档。
5. Common → wx.downloadFile：普通 WeChat JS 下载接口，URL 由调用方提供；目前没有证据把它与 Addressables AssetBundle 下载关联。
6. Framework → Addressables.LoadAudioClipAsync：通过资源 key 走 Addressables Provider 加载，URL 解析在 Provider 层。

## 结论

- 目前无法仅靠 51 个 WXAPKG 的 JS 内容恢复 launcher.downloadCatalog、ServiceDownload 或 DDZPath 的 native 实现。
- 继续重复检索同一批 JS 文件不会产生真实 CDN URL。
- 下一步若要完全还原下载 URL，必须找到 native/launcher 二进制、独立配置、真实运行时日志或包含 InternalId 完整值的资源请求记录。
- 对 split-chat Bundle，Catalog token 已有候选内部名称规则，但实际下载 host/path 仍未验证。

## 新增文件

- DDZ_WXAPKG_Native_Download_Bridge_Audit.csv：6 条调用与实现层边界。
- DDZ_WXAPKG_Payload_Extension_Inventory.csv：147 条内部文件记录的扩展名统计。
- Stage151_阶段报告.md。

## 进度估算

- 当前 WXAPKG native 下载桥接审计子任务：**100%**（确认 JS 归档中没有 native 实现）。
- split-chat 真实 URL 定位子任务：**40%**。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取包含 launcher/CS bridge/ServiceDownload/DDZPath 的 native 二进制或完整运行时符号。
2. 获取真实 Catalog InternalId 运行时值及 WXAssetBundleProvider 请求参数。
3. 找到四个 split-chat Bundle 的真实下载来源并下载二进制。
4. 解码 QuickChatVoiceCfg 实际配置，完成 Chat ID → Container key → AudioClip → bytes。
5. 对语音.zip 内嵌方言包进行逐文件哈希去重。

## 下一阶段（Stage152）

转向已验证的 AssetBundle 结构与 Catalog 记录：基于 BGM 样本确定 Container key 与 Addressables key 的对应模式；再从 Catalog 的 split-chat 记录和已知路径索引中筛选能够映射到候选 m_Name 的资源键。若无可验证映射，保留为待采集项，避免伪造 URL。
