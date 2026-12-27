# Stage136 阶段报告：BundleDeps.json 实际数据提取与聊天组核对

## 本阶段完成

从 `general/_468376753_481.wxapkg` 中按成员偏移和长度提取 `/assets/BundleDeps.json`，解析 JSON，并将 629 个 bundle key 与 62 个依赖模块数组展开为可查询索引。

## 结果

- BundleDeps 文件成功解析。
- bundle key：629。
- depends 模块名：62。
- 含 chat 的 bundle key：7。
- 含 sound / bgm / voice / audio 的 bundle key：0。
- 含 split 的 bundle key：0。

聊天相关 group key：
- `commonui_chat_group` → ModuleInGameBase, ModuleOutGame
- `ingamechat_group` → ModuleOutGame, ModuleBaseDDZ
- `ingamechat_commonuigroup_group` → ModuleOutGame, ModuleBaseDDZ
- `playingdlc_subcommon_ui_playerchatbubbles_group` → ModuleInGameBase, ModuleOutGame, ModuleBaseDDZ
- `snschat_group` → ModuleOutGame, ModuleBaseDDZ
- `snschat_commonuigroup_group` → ModuleOutGame, ModuleBaseDDZ
- `playlab_autochess_common_autochesschatcommon_group` → ModuleOutGame, ModuleBaseDDZ, ModuleAutoChess

## 重要判断

- BundleDeps 中存在 `commonui_chat_group`、`ingamechat_group`、`ingamechat_commonuigroup_group`、`snschat_group` 等聊天 UI/模块依赖组。
- BundleDeps 中没有任何名称包含 `sound`、`bgm`、`voice`、`audio` 或 `split` 的 bundle key。
- 因此不能把 `sound_split_chat_man_1/2` 或 `sound_split_chat_woman_1/2` 直接映射到这些聊天 UI group；它们是不同命名空间/资源层级，当前尚无精确关系。
- `depends` 的内容是 LoaderScript 模块名；`Ke(prefix)` 只加载这些模块，不负责构造 AssetBundle CDN URL。
- 这份 BundleDeps 文件可以证明聊天 UI group 与模块依赖，但不能证明聊天语音音频 Bundle 的 CDN 地址。

## 新增文件

- `DDZ_BundleDeps_Extracted.json`：从 WXAPKG 原始成员提取的 JSON。
- `DDZ_BundleDeps_Key_Index.csv`：629 个 bundle key 的依赖展开索引。
- `DDZ_BundleDeps_ChatGroup_Inventory.csv`：7 个聊天相关 group。
- `Stage136_阶段报告.md`。

## 进度估算

- BundleDeps 实际数据提取与 group 盘点子任务：**95%**。
- 项目总体工程范围加权估算：**89%**（不是运行时等价率，也不是交付完成率）。

## 未完成事项

1. 取得运行时 `QuickChatVoiceCfg.pbbin.mina` 与 `UIGameDecorationCfg3D.pbbin.app3d` 实际配置。
2. 查找 split-chat Bundle 名与 Addressables Catalog 内部 ID 的真实对应关系。
3. 恢复 AssetBundle 下载器的真实 CDN URL 拼接和缓存规则。
4. 解析 `语音.zip` 内嵌 HumanMale/HumanFemale ZIP 并做内容哈希比对。
5. 获取四个 split-chat Bundle 二进制，完成 112/380 等已有候选之外的音频对象映射。

## 下一阶段（Stage137）

转向 Catalog 与 Bundle 下载地址的关联：检查根目录 `catalog_e5feeb2017019dbf2a3c34be4b8f1422.bin`、Stage125 BundleName Index 与 Catalog 内部 ID，尝试定位四个 split-chat Bundle 的 InternalId、ProviderData 和远端 URL；同时继续寻找两份运行时 pbbin 配置的来源。
