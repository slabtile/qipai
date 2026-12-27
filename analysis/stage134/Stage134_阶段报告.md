# Stage134 阶段报告：QuickChat 运行时语音链路还原

## 本阶段完成

本阶段基于 Stage133 从 WXAPKG 内部实际提取的源码片段，首次把 QuickChat 的配置读取、聊天播放、试听路径、方言 ZIP 下载与资源解析串成一条可追溯链路。关键发现不再只是字符串命中，而是具体方法调用与路径拼接证据。

## 已确认的运行时链路

1. **配置注册与读取**
   - 配置名：`QuickChatVoiceCfg.pbbin.mina`。
   - 注册编号：114。
   - `ModuleBaseDDZ` 注册 protobuf 解码器，根结构包含 `CQuickChatDetail`、`CQuickChatDisplay`、`CQuickChatTag`、`CShopQuickChat`、`CAvatarGameActionQuickChat`、`CSpecialSceneQuickChatDisplay`、`CPartyQuickChatDisplay`、`CFarmQuickChat` 等集合。
   - `GameBase` 通过 `g.Jn("QuickChatVoiceCfg.pbbin.mina")` 读取配置，随后对 `j7b` 列表按 `xc` 建立 Map。根集合与字段的完整 protobuf tag/schema 尚未全部恢复。

2. **QuickChat ID 到语音文件**
   - `CQuickChatDisplay` 用 `QuickChatIDs` 与 `Items` 建立聊天 ID 和方言 item ID 的关联。
   - `CQuickChatDetail` 通过 ID 查询；`isAudition` 控制是否允许试听。
   - 若详情记录的 `CDNDownloadPath` 非空，试听路径直接使用该 CDN 路径。
   - 否则按 `Items` 中的方言 item ID 逐个生成候选语音路径。

3. **默认男女语音路径**
   - 男声：`Sound/Man/Chat_{soundID}.ogg`
   - 女声：`Sound/Woman/Chat_{soundID}.ogg`
   - `soundID` 由 `ResolveSoundID(QuickChatID)` 得到，不能直接假设等于 QuickChatID。

4. **自定义方言路径**
   - 先通过 `UIGameDecorationCfg3D.findUiGameDecorationDialect(dialectItemID)` 取 `extAttrDialect)。
   - `TryGetPersonalCharacterSoundDirs(gender,dialectItemID)` 返回个人角色声音目录。
   - 仅对包含 `Dialect_Package` 的目录拼接：`Sound/{directory}/Chat_{soundID}.ogg`。
   - 通过 `ResolvePlayablePath` 检查本地包文件或 Addressables 资源。

5. **方言包下载**
   - 旧版 OGG：使用 `extAttrDialect.downloadUrl` 下载 ZIP，保存为 `Sound/{URL文件名}.zip` 对应的 FullPackages 路径，再调用 `ExtractDialectVoiceZip` 解压；若语音目录已存在则跳过。
   - Mina/MP3：若 `HasMinaDialectMp3Config` 成立，走 `DownloadMinaDialect` 分支，URL 规范为 HTTPS，保存到 engine-cache 后解压。
   - 两条下载路径并存，不能把两类包混成同一资源体系。

6. **局内聊天实际播放**
   - `PlayChatVoiceByChatID(viewChair,chatID)` 先解析该座位玩家的方言 item ID，再检查 `FindVoicePackByTalkID(chatID)` 是否指定覆盖语音包。
   - 之后执行 `ResolveSoundID(chatID)`，并根据性别、方言 ID 决定直接播放还是先下载方言包再播放。

7. **Addressables / Catalog**
   - `ModuleJSMinaLiteRoot` 注册 `OnCheckPufferAssetBundle`，将 Bundle 名按 `_assets_all_` 切分并调用 `Ke(prefix)`。
   - `ModuleJSMinaRoot` 独立执行 DDZ Catalog 初始化、下载与 `LoadMultProjectCatalog`。
   - `Ke` 的实现、BundleDeps 解析、split-chat Bundle 名到最终 CDN URL 的映射仍待下一阶段确认。

## 新增文件

- `DDZ_QuickChatVoice_Runtime_Flow.csv`：12 个运行时链路节点，含源码偏移、证据片段、解释与置信度。
- `DDZ_QuickChatVoice_Config_Field_Evidence.csv`：12 个配置字段/标识及其代码使用证据。
- `Stage134_阶段报告.md`：本阶段完整报告。

## 进度估算

- QuickChat 运行时链路子任务：**78%**。
- 项目总体工程范围加权估算：**87%**（不是运行时等价率，也不是交付完成率）。

## 未完成事项

1. 从 `ModuleBaseDDZ` 中完整提取 51170 protobuf decoder，恢复 QuickChatVoiceCfg 每个子消息的字段名、类型和 tag 编号。
2. 读取或恢复 `QuickChatVoiceCfg.pbbin.mina` 实际配置数据，列出真实 QuickChat ID、展示组、CDNDownloadPath 和试听状态。
3. 解析 `TryGetPersonalCharacterSoundDirs`、`ResolveSoundID`、`FindVoicePackByTalkID` 的具体规则。
4. 追踪 `Ke(prefix)` 到 BundleDeps / Puffer 下载函数，恢复 Catalog Bundle 到 CDN URL 的拼接链。
5. 将上述运行时路径与 Stage131 的 380 条 Catalog Chat_N 路径、Stage130 的 70 个音频 Bundle 候选逐项关联。

## 下一阶段（Stage135）

优先恢复 protobuf decoder 51170 和 QuickChatVoiceCfg 配置 schema；然后继续追踪 `Ke`、BundleDeps、CDN 下载函数，建立 split-chat Bundle 的 URL 证据链。
