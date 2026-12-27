# Stage144 阶段报告：BGM Bundle UnityFS 头部与块目录解析

## 本阶段完成

解析仓库中可用的 BGM Bundle：
`sound_split_bgm_3_group_assets_all_bc8bd838ba74433fd6ad8eac55f990d7.bundle`

按 UnityFS v8 头部结构读取版本信息、块信息区、LZ4 压缩块目录和内部 CAB 文件目录。

## UnityFS 头部

- Signature：`UnityFS`
- Format version：8
- Unity version：`5.x.x`
- Unity revision：`2022.3.61t4`
- File size：2,784,676 bytes（与仓库文件长度一致）
- Header 结束偏移：50
- Block info 起始偏移：64（头部后有 14 bytes padding）
- Block info compressed/uncompressed：201 / 377 bytes
- Flags：`0x243`
- 解压后的 BlockInfo hash：全 0（不是可用的非零文件 hash）
- Data blocks：23 个，块标志均为 3
- 压缩块数据合计：2,784,404 bytes
- 解压后数据块合计：3,014,246 bytes

## 内部目录

UnityFS Directory Info 中存在两个 CAB 条目：

| 名称 | Offset | Size |
|---|---:|---:|
| `CAB-71a1d0c5f5a66196991e6a7f0696dd30` | 0 | 25,520 |
| `CAB-71a1d0c5f5a66196991e6a7f0696dd30.resource` | 25,520 | 2,988,726 |

两项大小之和为 3,014,246 bytes，与 23 个数据块解压后的总长度完全一致。

## 对 Catalog Token 的进一步排除

当前 BGM Bundle 已出现至少四类不同标识：
1. Bundle 文件名 hash 段：`bc8bd838ba74433fd6ad8eac55f990d7`。
2. Catalog 相邻 32 位 Token：`7491e9ae2dba37b96288024f8f26df8f`。
3. UnityFS CAB 名中的 32 位标识：`71a1d0c5f5a66196991e6a7f0696dd30`。
4. UnityFS BlockInfo hash：全零。

这些标识彼此不同；结合 Stage143 的原始 Bundle MD5 结果，已排除“Catalog 相邻 Token 就是 Bundle 原始 MD5”的简单解释。2,097,152 数值字段也不等于文件长度或解压后目录总长度。

## 新增文件

- `DDZ_BGM_UnityFS_Header_Probe.csv`：UnityFS 头部和目录摘要。
- `DDZ_BGM_UnityFS_Block_Manifest.csv`：23 个数据块的压缩/解压长度与 flags。
- `Stage144_阶段报告.md`。

## 进度估算

- 已下载 BGM Bundle 的 UnityFS 容器结构解析子任务：**100%**（头部、块表、目录表）。
- Catalog Token / Bundle 内部标识语义关联子任务：**40%**。
- 项目总体工程范围加权估算：**93%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 解压 UnityFS 的 23 个 LZ4 数据块，检查 CAB/SerializedFile 内部 Hash、CRC 和 AssetBundle 对象信息。
2. 对比 CAB 标识、文件名 hash、Catalog Token 与 AssetBundle 内部元数据，找出构建时生成规则。
3. 取得四个 split-chat Bundle 二进制并执行相同 UnityFS 分析。
4. 恢复 WX Provider 的 ResourceLocation → ProviderData → InternalId → CDN URL 映射。
5. 完成 QuickChat ID 到 AudioClip 对象和实际语音文件的闭环。

## 下一阶段（Stage145）

对 23 个数据块进行 LZ4 解压并拼接成 UnityFS 解压数据，分析 CAB SerializedFile 头、TypeTree/AssetBundle Container 与 AudioClip 对象；优先从已知 BGM 112 个 AudioClip 映射验证解析器，形成可复用的 split-chat Bundle 解析流程。
