# Stage143 阶段报告：Catalog 32 位 Token 与现存 BGM Bundle 哈希验证

## 本阶段完成

使用仓库中已存在的 BGM Bundle 二进制作为对照样本，对 Stage139/141 定位的 Catalog 32 位 Token 做实际哈希验证，避免仅凭 32 位十六进制格式就将其误判为 MD5。

## 验证结果

对文件：
`sound_split_bgm_3_group_assets_all_bc8bd838ba74433fd6ad8eac55f990d7.bundle`

计算得到：
- 文件大小：2,784,676 bytes。
- 原始 Bundle 文件 MD5：`c0827d557c9d11c830274ada2fbaead2`。
- Bundle 文件名字符串 MD5：`7a6053e2104cf4b986e7ad600a008a7a`。
- 文件名中的 32 位 hash 段：`bc8bd838ba74433fd6ad8eac55f990d7`。
- Catalog 相邻 32 位 Token：`7491e9ae2dba37b96288024f8f26df8f`。
- Catalog 路由块中的数值字段：2,097,152。

对比结果：
- 原始文件 MD5 ≠ Catalog 相邻 Token。
- 原始文件 MD5 ≠ 文件名 hash 段。
- 文件名字符串 MD5 ≠ 文件名 hash 段。
- Bundle 实际文件大小也不等于路由块中的 2,097,152。

## 结论

1. Catalog 相邻 32 位 Token **不能认定为 Bundle 原始文件 MD5**。
2. 文件名里的 32 位 hash 段也不是该文件名字符串的直接 MD5。
3. 2,097,152 不是该 BGM Bundle 的实际文件长度，不能据此把它解释成 Bundle 大小。
4. 这三个字段更可能属于不同的构建/资源标识或 ProviderData 字段，但当前没有证据确认其具体语义。

这次验证排除了一个很容易造成错误映射的假设：不能用 Catalog Token 直接对照下载文件 MD5 来认定资源身份。

## 新增文件

- `DDZ_Catalog_BGM_Token_Hash_Validation.csv`：BGM Bundle 文件大小、原始 MD5、文件名 hash 段与 Catalog Token 的比对结果。
- `Stage143_阶段报告.md`。

## 进度估算

- Catalog 相邻 Token 语义验证子任务：**30%**（已排除“原始 Bundle MD5”这一解释）。
- InternalId / ProviderData 关联还原子任务：**56%**。
- 项目总体工程范围加权估算：**92%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 继续识别 Catalog Token 的真实来源（构建 hash、缓存 key、资源定位 ID 或其他字段）。
2. 对 BGM Bundle 内部 UnityFS/AssetBundle header 做解析，查找是否存在可对应的内部 Hash/CRC。
3. 对四个 split-chat Bundle 的 Token 做同类验证，待取得二进制后完成。
4. 解码 ResourceLocation 与 ProviderData 的完整关系，恢复真实 URL。
5. 获取 split-chat Bundle 并完成 AudioClip 对象级映射。

## 下一阶段（Stage144）

分析已下载 BGM Bundle 的 UnityFS/AssetBundle 头部与内部元数据，提取 UnityFS header 中的 bundle hash、CRC、压缩块信息等可验证字段，与 Catalog 文件名 hash 段和相邻 Token 对比。这样可以判断 Catalog 的两个 32 位标识是否分别对应文件内部 hash、缓存 key 或构建标识。
