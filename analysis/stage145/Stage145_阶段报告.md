# Stage145 阶段报告：UnityFS 23 个 LZ4 块解压与 CAB 分离

## 本阶段完成

基于 Stage144 的块表，对 BGM Bundle 的 23 个数据块逐块进行 LZ4 解压，并按 UnityFS Directory Info 的偏移/长度切分 CAB 主文件与 resource sidecar。

## 解压验证

- UnityFS BlockInfo：从偏移 64 读取，201 bytes 压缩数据解压为 377 bytes。
- BlockInfo 后对齐到偏移 272，作为数据块区起点。
- 23 个块全部成功解压。
- 解压数据总长：3,014,246 bytes。
- UnityFS Directory Info 的两个文件长度合计：3,014,246 bytes。
- 两个目录切片均与解压数据长度完全吻合，无缺失或越界。
- 压缩块数据区恰好消费到文件末尾，未留下额外字节。

## CAB 文件头

主 CAB：
`CAB-71a1d0c5f5a66196991e6a7f0696dd30`

- Directory offset：0。
- Directory size：25,520 bytes。
- SerializedFile format version：22。
- 扩展头字段读取值：metadataSize 2,797、fileSize 25,520、dataOffset 2,848。
- fileSize 与 UnityFS Directory Info 中 CAB 长度完全一致。

资源 sidecar：
`CAB-71a1d0c5f5a66196991e6a7f0696dd30.resource`

- Directory offset：25,520。
- Directory size：2,988,726 bytes。

## 解析边界

本阶段已经完成 UnityFS 层解压和 CAB/resource 文件切分；尚未完整解析 SerializedFile 的 metadata、TypeTree、ObjectInfo、AssetBundle Container 和 AudioClip 对象。CAB 头部后续元数据布局需要按 SerializedFile v22 规则继续解析，不能仅凭头字段推断对象映射。

## 新增文件

- `DDZ_BGM_UnityFS_Decompressed_Container_Manifest.csv`：CAB 主文件和 resource sidecar 的偏移/长度。
- `DDZ_BGM_SerializedFile_Header_Probe.csv`：SerializedFile v22 头部字段与验证结果。
- `Stage145_阶段报告.md`。

## 进度估算

- BGM UnityFS 解压与目录切分子任务：**100%**。
- CAB SerializedFile metadata / ObjectInfo 解析子任务：**15%**。
- 项目总体工程范围加权估算：**93%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 解析 SerializedFile v22 metadata，恢复 TypeTree、ObjectInfo、外部引用和 Container。
2. 将 CAB Container 中的 AssetBundle key 映射到 AudioClip PathID。
3. 对照 Stage127/129 的 112 条 AudioClip 与对象映射，验证完整性。
4. 用相同解压器解析四个 split-chat Bundle（取得二进制后）。
5. 完成 Catalog InternalId/ProviderData 到真实 CDN 下载 URL 的闭环。

## 下一阶段（Stage146）

解析 CAB SerializedFile v22 的 metadata：先确认 Unity version、target platform、type tree flag、type metadata、ObjectInfo 数量与 PathID；再恢复 AssetBundle Container 的 key → AssetInfo 映射，并与 Stage127/129 的 BGM Manifest 做逐项核验。
