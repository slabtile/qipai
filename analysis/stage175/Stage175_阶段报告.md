# Stage175 阶段报告：AssetBundle PreloadTable / Container 映射解析

## 本阶段范围

基于 Stage174 已验证的 UnityFS / SerializedFile v22 解析结果，继续读取每个 CAB 内 `classID=142` 的 AssetBundle 对象，解析 `m_Name`、`m_PreloadTable` 与 `m_Container`。

## 核心结果

1. **18/18 个 AssetBundle 对象成功解析**，读取到 18 个 `m_Name`，与 Stage170 候选及 Stage174 二进制读取值一致。
2. **18/18 个 PreloadTable 成功读取**，共 68,779 条 PPtr 记录：64,024 条 `fileID=0` 的本地引用均能在当前 SerializedFile 对象表中找到；另有 4,755 条 `fileID!=0` 引用，属于非本地文件引用，本阶段未继续解析其 ExternalFiles 对应关系。
3. **18/18 个 Container 表成功解析**，共 1,419 条映射记录。
4. **1,419/1,419 Container 记录校验通过**：每条记录的 `preloadIndex + preloadSize` 均落在当前 PreloadTable 范围内；Container 的 `fileID=0` 与 PathID 均能定位到同一 SerializedFile 的对象记录。
5. Container 的原始字符串键完整保留为 `container_key`，不擅自将短键（如 `0`、`00`、`5`、`d`）解释为人类可读资源路径或音频语义。
6. 18 个 SerializedType 表中均未出现 Unity `AudioClip` 的 classID 83；本次 1,419 个 Container 目标对象也没有 AudioClip。由此确认：**这 18 个已采集 Bundle 不是 QuickChat / split-chat AudioClip 资源包**。其中 `commonui_chat_group` 与 `socialteam_commonuigroup` 仍然只是 UI / 社交 UI 资源组，不能视为语音资源。

## 产物

- `DDZ_Stage175_AssetBundle_Container_Entries.csv`：1,419 条 Container 映射，包含原始键、Preload 范围、fileID、PathID、目标 classID / 对象大小及引用校验状态。
- `DDZ_Stage175_AssetBundle_Container_Summary.csv`：18 个 Bundle 的 PreloadTable / Container 统计及本地、非本地引用数量。
- `parse_assetbundle_container.py`：可复用的 Container 解析脚本，调用 `../stage174/parse_device_unityfs.py`；需要 Python `lz4` 依赖。

## 进度估算

- 18 个 AssetBundle 对象定位与 m_Name：18/18（100%）
- PreloadTable 结构读取：18/18（100%）
- Container 结构读取：18/18（100%）
- Container → 本地 PathID 解析与 Preload 范围校验：1,419/1,419（100%）
- PreloadTable 非本地 PPtr 关联：4,755 条，待 ExternalFiles 映射
- 596 条设备缓存路径的二进制覆盖：18/596（约 3.02%）
- 总体工程范围加权估算：**96%**（估算值，不是运行时等价率或交付完成率）。当前阶段完成的是已采集 UI / 游戏资源 Bundle 的 Container 映射；音频语音配置与 split-chat Bundle 仍缺失，因此不提高总体估算。

## 未完成事项

1. 解析 SerializedFile 的 ExternalFiles 表，将 4,755 条非本地 PPtr 映射到具体依赖 CAB / Bundle。
2. 将 Container `container_key` 与 Catalog、Addressables 资源路径及运行时加载 key 关联，确定键的真实语义。
3. 当前 18 个 Bundle 未包含 AudioClip；仍需取得 `sound_split_chat_*`、BGM / Voice 相关 Bundle 的实际二进制。
4. 取得 `QuickChatVoiceCfg.pbbin.mina`、`UIGameDecorationCfg3D.pbbin.app3d` 与 `.md5` 的实际文件内容。
5. 596 条路径中仅 18 条有二进制；扩展设备采集脚本，补齐剩余 578 个 Bundle，并优先筛选音频、语音、配置和相关依赖。

## 下一阶段

继续解析 ExternalFiles / Dependency 映射，并从 Catalog 的 596 条缓存路径中自动筛选语音、音频及其依赖 Bundle；同时修复采集脚本的配置路径逐条输出问题，并支持批量拉取全部缺失 Bundle。