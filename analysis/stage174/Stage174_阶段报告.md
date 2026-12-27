# Stage174 阶段报告：18 个设备 Bundle 的 UnityFS / SerializedFile 对象级解析

## 本阶段输入与解析范围

- 输入：用户上传的 `Device_Cache_Collection.zip`（根目录已有原始 ZIP，不重复上传）。
- 解析对象：18 个设备缓存 `.bundle` 文件，全部与 Stage169 的 18 条设备 Bundle 记录一一对应。
- 解析器：新增 `parse_device_unityfs.py`，支持当前实测的 UnityFS v8、flags `0x243`、LZ4/LZ4HC 数据块和 SerializedFile v22（TypeTree disabled）布局。

## 核心结果

1. **18/18 BlockInfo 成功解码**。`flags=0x243` 的关键是头部结束后按 16 字节边界对齐 BlockInfo；本批次 BlockInfo 起始偏移均为 64。此前 Stage173 初检未应用该对齐，故当时的解码失败已在本阶段纠正。
2. **265/265 个数据块成功解压**，块 flags 均为 `3`；压缩数据块合计 9,788,294 bytes，解压后数据合计 33,719,958 bytes。
3. **18/18 UnityFS Directory 目录项验证通过**。每个 Bundle 均包含一个 CAB 条目，CAB size 与解压数据总长度一致。
4. **18/18 SerializedFile v22 头部验证通过**。引擎版本均为 `2022.3.61t4`，平台字段均为 47，端序均为 little-endian，TypeTree 均关闭；SerializedFile 声明文件长度与 CAB 实际长度 18/18 一致。
5. **18/18 Type 表与对象表解析通过**：合计 473 个 SerializedType、61,370 个对象记录；每个对象的 type index 和数据范围均在文件边界内。
6. **18/18 AssetBundle 对象（classID=142）定位成功**。均为 PathID=1。读取对象首字段字符串得到真实 `m_Name`，18/18 与 Stage170 从 Catalog 提取的候选 32hex Token 完全匹配。至此 Stage170 候选 `m_Name` 已获得二进制实证。

## 重要映射示例

| 设备 Bundle | 二进制读取的 AssetBundle m_Name |
|---|---|
| `commonui_chat_group_assets_all_ef370d5115ee5369da7bb61ad1574993.bundle` | `91a29148b624226ce9373d18b2a02efe.bundle` |
| `socialteam_commonuigroup_group_assets_all_f34cf516620af273e277ef7768b3c83c.bundle` | `98c4d145f85d6ca56e10ddaa1d70ae52.bundle` |
| `playingdlc_sanguo_ui_result_group_assets_all_48d6b20cfe8f0ee6091152e2fd8fff76.bundle` | `595d35fc0d76611d81a2b6af7c082cde.bundle` |

以上是 Unity SerializedFile 内部 AssetBundle 对象直接读取的 `m_Name`，不再是仅凭 Catalog 相邻字段推测。

## 本阶段产物

- `DDZ_Stage174_UnityFS_SerializedFile_Inventory.csv`：18 个 Bundle 的 BlockInfo、数据块、CAB、SerializedFile、对象数、AssetBundle `m_Name` 和 Stage170 匹配结果。
- `parse_device_unityfs.py`：可复用解析脚本；依赖 Python `lz4` 包（`python -m pip install lz4`）。

## 进度估算

- 本批次 UnityFS BlockInfo / Directory 解析：100%
- 本批次数据块解压：265/265（100%）
- 本批次 SerializedFile v22 头部、Type 表、Object 表解析：18/18（100%）
- Stage170 候选 AssetBundle `m_Name` 二进制验证：18/18（100%）
- 596 条缓存路径对应二进制覆盖：18/596（约 3.02%）
- 总体工程范围加权估算：**96%**（估算值，不是运行时等价率或最终交付完成率）。本阶段验证的是已取得的 18 个 UI/游戏资源 Bundle，尚未拿到 QuickChatVoiceCfg 与 split-chat 语音 Bundle，因此核心语音映射闭环仍未完成。

## 未完成事项

1. 当前 18 个 Bundle 中，`commonui_chat_group` 和 `socialteam_commonuigroup` 是聊天 UI / 社交 UI 资源组，不能把它们等同于 split-chat 语音资源。
2. 需要解析 AssetBundle 对象内的 `m_PreloadTable`、`m_Container`，将这些 Bundle 内部资源路径映射到 PathID / typeID；当前 CSV 已有完整对象表计数，但尚未生成 Container 映射表。
3. 仍需取得 `QuickChatVoiceCfg.pbbin.mina`、`UIGameDecorationCfg3D.pbbin.app3d` 及 sidecar 的实际字节内容。
4. 仍需取得四个 `sound_split_chat_*` Bundle 二进制，以及其余音频相关缓存 Bundle。
5. 596 条缓存路径中仅 18 个有二进制；需要扩展采集脚本，按路径清单补齐其余 578 个文件，优先音频与配置目标。

## 下一阶段

继续解析 AssetBundle classID=142 对象中的 PreloadTable / Container 结构，建立 18 个 Bundle 的内部资源名到 SerializedFile PathID 映射；同时更新设备采集脚本，逐条拉取 3 个配置文件路径和所有尚未采集的 Bundle 路径，优先命中语音与音频资源。