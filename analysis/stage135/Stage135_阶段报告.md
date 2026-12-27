# Stage135 阶段报告：QuickChatVoiceCfg Protobuf Schema 与 BundleDeps 逻辑

## 本阶段完成

1. 从 WXAPKG 内部模块 `ModuleBaseDDZ/game.js` 的模块 51170 中完整提取 `QuickChatVoiceCfg` protobuf decoder。
2. 恢复根配置 9 个字段及主要子消息字段、tag 编号、类型和重复属性。
3. 追踪 `ModuleJSMinaLiteRoot` 的 `BundleDeps.json`、`Qe`、`Ke` 与 Addressables Puffer hook。
4. 检查 `ModuleGameUpdateMina` 的下载适配器，确认其部分方法是空/占位实现，不能作为真实 Bundle 下载地址依据。

## QuickChatVoiceCfg Schema 关键结论

- `CQuickChatDetail` 字段已恢复：`ID`、`Text`、`TextPc`、`SoundID`、`TagName`、版本范围、`SceneLimited`、`isAudition`、`CDNDownloadPath`。
- `CQuickChatDisplay` 字段已恢复：`SituationID`、`Items`、`QuickChatIDs`、版本范围、`PlayCardVoiceFileNames`。
- 还恢复商城、角色动作、特殊场景、派对、经典聊天和农场聊天消息结构。
- Schema CSV 中的 tag 编号来自 decoder 的 switch 分支，不是根据字段名推测。
- `versionRanges` / `versionRangesPc` 的嵌套消息类型来自外部模块 `D.nk`，本阶段未继续展开。

## BundleDeps / Puffer 逻辑结论

- `assets/BundleDeps.json` 的结构被运行时代码直接访问为 `{bundles, depends}`。
- `bundles[BundlePrefix]` 保存依赖数组索引，`depends[index]` 得到依赖模块名。
- `Ke(prefix)` 只筛选未加载的 LoaderScript 模块并执行 `LoaderScript.loadModule(name,false)`。
- Addressables 的 `OnCheckPufferAssetBundle` 把 Bundle 名按 `_assets_all_` 截断，再交给 `Ke`；这不是资源 CDN URL 的构造流程。
- `ModuleGameUpdateMina` 的适配器中 `GetBundleDepBundles` 返回空数组、`IsDownloadableAB` 返回 false；下载 helper 的底层 `DownloadFile` 参数为空字符串。因此不能用这段占位代码声称已找到了 split-chat Bundle 下载地址。
- DDZ Catalog 则通过 `launcher.downloadCatalog` 下载，最终 URL 由 launcher 外部实现提供。

## 新增文件

- `DDZ_QuickChatVoiceCfg_Protobuf_Schema.csv`：58 条字段定义。
- `DDZ_BundleDeps_Runtime_Logic.csv`：8 个运行时逻辑节点。
- `Stage135_阶段报告.md`。

## 进度估算

- QuickChatVoiceCfg Schema 恢复子任务：**92%**。
- BundleDeps/Puffer 逻辑定位子任务：**68%**。
- 项目总体工程范围加权估算：**88%**（不是运行时等价率，也不是交付完成率）。

## 未完成事项

1. 取得真实 `QuickChatVoiceCfg.pbbin.mina`，解码实际聊天 ID、CDNDownloadPath 和各展示分组。
2. 展开 versionRanges/versionRangesPc 子消息的结构。
3. 从 `UIGameDecorationCfg3D` 配置中恢复各 DialectItemID 对应的 extAttrDialect.downloadUrl/packageFileName。
4. 定位实际 `BundleDeps.json` 和 `catalog.json`，确认 Catalog bundle key 到依赖/下载路径的映射。
5. 获取四个 split-chat Bundle 二进制，完成 AudioClip 映射。

## 下一阶段（Stage136）

继续检查仓库和 WXAPKG 资源中的 `QuickChatVoiceCfg.pbbin.mina`、`UIGameDecorationCfg3D`、`BundleDeps.json` 与 Catalog 文件；先盘点实际数据是否存在，再对可获得的二进制配置进行 protobuf 解码，不重复下载已有资源。
