# Stage132 阶段报告：归档内部清单与 Catalog 语音路径交叉核对

## 本阶段工作

1. 对仓库中的 `ddz.zip`、`general.zip`、`语音.zip`、男女方言 ZIP 和 Stage127 BGM ZIP 读取 ZIP 中央目录，核对真实内部文件名、CRC32、压缩/解压尺寸及目录偏移。
2. 对男女方言包的 `Chat_N.ogg` 文件名与 Stage131 Catalog Chat 路径做双向候选核对。
3. 对 Stage127 BGM ZIP 内的 MP3 文件逐项与既有 AudioClip Manifest 的路径和对象字段核对。
4. 检查重复归档及未能直接解包的嵌套输入，明确记录证据边界。

## 归档检查结果

| 归档 | ZIP 内部项目 | 音频文件 | 结论 |
|---|---:|---:|---|
| `ddz.zip` | 52（含目录项） | 0 | 含 51 个 WXAPKG 文件 |
| `general.zip` | 52（含目录项） | 0 | 与 `ddz.zip` 的 Git blob SHA 相同，为完全相同归档 |
| `语音.zip` | 2 | 0（外层） | 内含 HumanFemale / HumanMale 两个嵌套 ZIP |
| 男声 `manhuangyouxinan_Dialect_Package.zip` | 97 | 95 OGG | 已建立文件清单 |
| 女声 `manhuangyouxinv_Dialect_Package.zip` | 97 | 95 OGG | 已建立文件清单 |
| Stage127 BGM ZIP | 113 | 112 MP3 | 112 个 MP3 均与 Stage127 Manifest 路径匹配 |

## Catalog Chat 文件名交叉核对

- Stage131 Catalog Chat 路径：380 条，唯一 Chat ID：90 个。
- 男声方言包中可按文件名精确匹配：14 个不同 Chat_N 文件；Catalog 路径匹配数：203。
- 女声方言包中可按文件名精确匹配：14 个不同 Chat_N 文件；Catalog 路径匹配数：203。
- 该匹配只证明文件名候选存在，不证明游戏运行时把某个 Catalog 路径绑定到该方言包，也不代表不同来源的同名音频内容相同；本阶段以 ZIP 中央目录 CRC32 作为归档内校验字段，尚未对压缩数据解码后计算音频文件 SHA-256。

## 重要发现与限制

- `ddz.zip` 与 `general.zip` 的 Git blob SHA 相同：c4170fd4dd590ae07479606e050d3eb9042a5274。因此两者是同一份归档的重复副本，不应重复分析或重复上传。
- `语音.zip` 外层只含两个嵌套 ZIP；本阶段仅读取外层目录，没有对嵌套压缩数据解压，因此没有声称其内部音频已逐项核验。
- 仓库中四个 split-chat AssetBundle 仍未出现在当前文件树；本阶段无法完成它们的 AudioClip 对象映射。
- 本阶段没有重新下载任何 URL；沿用仓库已有归档与索引。

## 进度估算

- 本阶段归档盘点与 Catalog 文件名交叉核对：**82%**。
- 项目总体工程范围加权估算：**84%**（不是运行时等价率，也不是交付完成率）。

## 未完成事项

1. 解包 `语音.zip` 内的 HumanMale / HumanFemale 两个嵌套 ZIP，并与现有方言包逐文件 CRC/SHA 比较。
2. 解析 WXAPKG 内部文件表，定位运行时配置、Catalog、Addressables、QuickChat 配置和 Bundle 下载清单。
3. 获取四个 split-chat Bundle 二进制，完成 `m_Container -> AudioClip` 映射。
4. 对相同文件名的 Chat 音频做内容哈希与音频时长/声道核验，避免把同名资源误认为同一内容。
5. 从运行时配置中确认 QuickChat ID 到具体资源路径/语音包的绑定关系。

## 下一阶段（Stage133）

优先解析 WXAPKG 包头和内部文件表，识别主包/分包与资源配置；随后抽取可读 JS/JSON 配置，寻找 QuickChat 运行时映射及 split-chat Bundle 的真实下载地址。
