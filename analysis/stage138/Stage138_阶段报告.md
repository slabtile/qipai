# Stage138 阶段报告：Catalog 自定义头部字段探测

## 本阶段完成

重新读取仓库原始 Catalog 二进制 `catalog_e5feeb2017019dbf2a3c34be4b8f1422.bin`，按小端序核对头部：
- Magic：`0x66C4D24A`
- Version：`1`
- Header size 字段：`0x24`（36 bytes）
- 后续 36 bytes 可解析为 9 个 32-bit 字段。

## 头部字段探测结果

- 字段 0 指向偏移 446824，内容以 `AddressablesMainContentCatalog` 开始。
- 字段 3 指向偏移 448096，附近进入 Catalog BundleName 字符串区。
- 字段 4 为 `0xFFFFFFFF`，应视为 sentinel/缺省字段，不能当作有效文件偏移。
- 字段 7 指向偏移 6814302，附近可见 `2DResources/Spine/...` 资源路径。
- 字段 6、8 指向约 7.59 MB 区域，当前样本表现为二进制表数据。
- 字段 1、2、5 指向约 446–447 KB 的元数据/索引邻近区域。

## 解析边界

目前只确认了头部数值、有效范围和各偏移处的字节样本；“string-region / bundle-name region / metadata region / binary table region”均为暂定分类，不代表已经恢复其结构语义。仍未证明这些偏移分别对应 Key、InternalId、ProviderData 或 Dependency 表。不能从单个指针样本推导完整 Catalog schema。

## 新增文件

- `DDZ_Catalog_Header_Field_Probe.csv`：9 个头部字段的十进制/十六进制值、偏移和目标位置样本。
- `Stage138_阶段报告.md`。

## 进度估算

- Catalog 头部字段定位子任务：**25%**。
- 项目总体工程范围加权估算：**90%**（不是运行时等价率，也不是交付完成率）。

## 未完成事项

1. 判断字段 0–8 的真实数据类型、记录数量、长度与相互关系。
2. 解析约 446 KB 元数据区和约 6.8–7.6 MB 索引/路径区。
3. 恢复 Catalog Key → InternalId → ProviderData → Dependencies 的映射。
4. 从自定义 Provider 解析真实下载路径或运行时 URL 拼接规则。
5. 将四个 split-chat Bundle 的 InternalId 与实际二进制资源关联。

## 下一阶段（Stage139）

从字段 0、3、5、7 的目标偏移入手，逐段读取周围字节并对照已知字符串索引，确定字符串表边界、记录长度和可能的偏移数组；优先恢复 BundleName 与路径字符串之间的结构，而不是继续做无差别字符串扫描。
