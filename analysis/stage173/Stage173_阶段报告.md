# Stage173 阶段报告：设备缓存 ZIP 校验与 Bundle 二进制初检

## 本阶段输入

- 用户上传：`Device_Cache_Collection.zip`
- 压缩包内文件：21 个（18 个 `.bundle`、2 个 `.txt`、1 个 `.csv`）
- 文件总解压大小：9,956,280 bytes
- 18 个 Bundle 合计：9,792,038 bytes

## 已完成工作

1. 解压并逐项核对 SHA256 清单：清单包含 20 条记录（不包含清单文件自身），**20/20 文件大小与 SHA256 均匹配**。
2. 18/18 个 Bundle 均以 `UnityFS` 签名开头，UnityFS 格式版本均为 8；头部声明引擎版本均为 `2022.3.61t4`，Player 版本字段为 `5.x.x`。
3. 18/18 个 Bundle 文件名与 Stage169 设备缓存清单、Catalog 精确匹配；Stage170 的 32 位十六进制相邻 Token 可作为候选 AssetBundle `m_Name`，但**本阶段没有把候选当作已验证的二进制 m_Name**。
4. `all_bundle_paths.txt` 中解析出 596 条唯一 Bundle 缓存路径。压缩包只实际包含其中 18 个 Bundle 二进制；其余 578 个路径目前只有路径记录，没有对应二进制文件。
5. `config_remote_paths.txt` 中包含 3 个配置文件路径：`QuickChatVoiceCfg.pbbin.mina`、`UIGameDecorationCfg3D.pbbin.app3d`、`UIGameDecorationCfg3D.pbbin.app3d.md5`。压缩包没有包含这些文件的内容。
6. 本次 596 条 Bundle 路径清单未出现 `sound_split_chat_*`；因此四个 split-chat Bundle 二进制仍未取得。 `commonui_chat_group` 和 `socialteam_commonuigroup` 是 UI/依赖组，不能据此视为语音 Bundle。

## 二进制解析状态与限制

- 已完成 UnityFS 文件头读取与格式识别。
- 这批 Bundle 使用 flags `0x243`。当前解析器尚未成功解码其压缩 BlockInfo / Directory 元数据，因此尚未读取 SerializedFile 列表、Container、AssetBundle `m_Name`、对象类型和 PathID。
- 不据文件名或 Catalog Token 推断内部对象映射；需要继续完善对该 UnityFS 变体的 BlockInfo 读取，再做对象级验证。

## 阶段产物

- `DDZ_Stage173_DeviceBundle_Binary_Inventory.csv`：18 个 Bundle 的大小、SHA256、UnityFS 头字段、Catalog 对照及解析状态。
- 原始用户上传 ZIP 保留在仓库根目录的 `Device_Cache_Collection.zip`，本阶段不重复上传副本。

## 进度估算

- 本阶段采集包完整性验证：100%
- 18 个 Bundle 文件头识别：100%
- UnityFS BlockInfo / Directory 解码：0%（本阶段尚未成功）
- 18 个 Bundle 对象级映射：0%（依赖 BlockInfo 解码）
- 596 条路径对应二进制覆盖：18/596（约 3.02%）
- 总体工程范围加权估算：**96%**（估算值；不是运行时等价率或最终交付完成率）。本阶段增加了设备二进制实证，但没有完成音频相关核心对象映射，因此不据此上调总体估算。

## 未完成事项

1. 解码 UnityFS flags `0x243` 的 BlockInfo / Directory，验证 Stage170 候选 `m_Name`。
2. 从 578 个未取得二进制的缓存路径中优先补齐音频、语音、QuickChat、BGM 和相关依赖 Bundle。
3. 取得三个配置文件的实际字节内容，尤其是 `QuickChatVoiceCfg.pbbin.mina`。
4. 取得四个 `sound_split_chat_*` Bundle 的二进制。
5. 对取得的 SerializedFile 继续解析 Container、PreloadTable、对象类型与 PathID，建立 QuickChat 显示文本、语音资源、音频文件的真实映射。

## 下一阶段

优先修复 UnityFS 2022.3.61t4 / flags `0x243` BlockInfo 解析；并改进设备采集脚本：按 596 条路径清单批量拉取缺失 Bundle，而不是只拉取固定的 18 个已知文件。配置文件路径应逐条输出并单独拉取，避免当前 `config_remote_paths.txt` 将三条路径连接在一起。