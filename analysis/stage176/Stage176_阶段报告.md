# Stage176 阶段报告：SerializedFile ExternalFiles / Dependency 映射

## 本阶段范围

在 Stage175 的 PreloadTable 解析基础上，继续解析 SerializedFile 元数据尾部的 ScriptReferences 与 ExternalFiles，并按 Unity PPtr 的 `fileID` 将 PreloadTable 中的非本地引用关联到 ExternalFiles 表。

## 核心结果

1. **18/18 个 SerializedFile 的 ScriptReferences / ExternalFiles 表解析成功**。
2. 合计解析出 **256 条 ExternalFiles 记录、96 个唯一 external path**；ScriptReferences 共 233 条。
3. 18 个 AssetBundle 的 PreloadTable 合计 68,779 条 PPtr：64,024 条本地 `fileID=0` 引用，4,755 条非本地引用。**4,755/4,755 非本地引用均能落到当前 SerializedFile 的 ExternalFiles 索引范围内**，没有越界 fileID。
4. 256 条 ExternalFiles 记录中，5 条引用（对应 4 个唯一 CAB）可以与本次已采集的 18 个 CAB 直接匹配：
   - `playingdlc_babapai_scene` → `operatingcommon_shader_character`（CAB `d17347fd...`）
   - `playingdlc_bipai_ui_playing` → `operatingcommon_font_magpiefontmaterial`（CAB `1506299d...`）
   - `playingdlc_hunao_effect` → `operatingcommon_shader_character`（CAB `d17347fd...`）
   - `playingdlc_shidianban_ui` → `commonui_chat_group`（CAB `2ad11932...`）
   - `playingdlc_shuanglongbean_effect` → `operatingcommon_globalcommon_effect_texture_fire`（CAB `24f296c3...`）
5. 其余 **92 个唯一 external path** 在当前 18 个 Bundle 中没有对应 CAB；仍需通过 596 条缓存路径、BundleDeps 或后续设备采集定位其所属 Bundle。
6. ExternalFiles 路径多为 `archive:/CAB-<id>/CAB-<id>`。本阶段只把它作为 SerializedFile 中的依赖路径记录，不把 CAB ID 错当成 Bundle 文件名 hash 或 AssetBundle `m_Name`。

## 本阶段产物

- `DDZ_Stage176_ExternalFile_Reference_Manifest.csv`：256 条 ExternalFiles 记录，含 source Bundle、1-based fileID、GUID、type byte、原始路径及被 PreloadTable 引用次数。
- `DDZ_Stage176_ExternalFile_Summary.csv`：18 个 Bundle 的 ScriptReferences、ExternalFiles、PreloadTable 引用统计。
- `parse_externalfiles.py`：可复用的 ExternalFiles 解析脚本，依赖 Stage174 的 `parse_device_unityfs.py` 与 Python `lz4`。

## 进度估算

- 18/18 ScriptReferences / ExternalFiles 表读取：100%
- 4,755 条非本地 PPtr → ExternalFiles fileID 关联：100%
- 256 条 ExternalFiles 记录提取：100%
- 256 条中与当前 18 个已采集 CAB 直接匹配：5 条引用 / 4 个唯一 CAB
- 未匹配 ExternalFiles 路径：92 个唯一路径，待定位所属 Bundle
- 596 条缓存路径对应二进制覆盖：18/596（约 3.02%）
- 总体工程范围加权估算：**96%**（估算值，不是运行时等价率或交付完成率）。本阶段闭合了已采集 Bundle 内部的 fileID → ExternalFiles 路径关系，但仍缺少大部分依赖 Bundle 和音频语音资源，因此不提高总体估算。

## 未完成事项

1. 将 92 个未匹配的 ExternalFiles CAB ID 与 Catalog / BundleDeps / 596 条缓存路径交叉关联，找到对应 Bundle 文件名。
2. 补采这些依赖 Bundle 的实际二进制，并使用 Stage174/175/176 解析器批量解析。
3. 当前 18 个 Bundle 的 Type 表没有 AudioClip classID 83；仍需取得真正的 `sound_split_chat_*` 和 Voice / BGM 资源包。
4. 取得 `QuickChatVoiceCfg.pbbin.mina`、`UIGameDecorationCfg3D.pbbin.app3d` 与 `.md5` 的实际字节内容。
5. 修复设备采集脚本，使其按完整 596 条 Bundle 路径及 3 条配置文件路径批量拉取，而不只拉取固定 18 个 Bundle。

## 下一阶段

建立 CAB ID → BundleDeps key / Catalog location 的交叉索引，优先定位 92 个缺失依赖中与 chat、voice、sound、audio 相关的项；同时修复 Stage171 采集脚本，输出规范的逐行配置路径清单并支持批量补采。