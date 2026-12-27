# Stage172 阶段报告：Stage146–171 核心产物回读与完整性 QA

## 本阶段完成

逐项从 GitHub main 分支重新读取 Stage146、147、153、157、164、166、169、170、171 的核心产物，核对文件可读性、行数和关键映射数量。

## 核心 QA 结果

- Stage146：112 条 AudioClip PathID 与 Stage127 Manifest 全部匹配（修正了此前 CSV 解析器漏掉末尾无换行记录的问题）。
- Stage147：112/112 Container PathID 与 112/112 PreloadTable PathID 全部匹配。
- Stage157：218 个 OGG 均 CRC32 校验通过，SHA256 全部唯一；同名不同内容组已单独记录。
- Stage164：统一资源索引共 1,568 条，包括 1,238 条 Catalog VoicePath、112 条 BGM AudioClip、218 条实际 OGG 二进制。
- Stage166：QuickChat Detail 模板覆盖 1,376 个唯一 Detail ID，关系表保留 DialectItemID/QuickChatID 多对多关系。
- Stage169：18/18 设备快照 Bundle 在 Catalog 中精确定位，13/18 同时存在于 BundleDeps key。
- Stage170：18/18 设备 Bundle 均找到 Catalog 相邻 32hex Token，待设备二进制验证实际 m_Name。
- Stage171：全缓存目录扫描与 ADB 提取脚本已提交，已修复 PowerShell 路径 TrimStart 参数。

## 新增文件

- DDZ_Stage146_171_Core_Artifact_QA.csv：12 个核心产物回读、行数、字节数与 Git blob SHA。
- DDZ_Stage172_Core_Metric_Summary.csv：16 项关键映射/完整性指标。
- Stage172_阶段报告.md。

## 当前总体进度

**96%**（工程范围加权估算，不是运行时等价率或最终交付完成率）。

## 真正阻塞后续闭环的输入

1. QuickChatVoiceCfg.pbbin.mina 原始二进制。
2. UIGameDecorationCfg3D.pbbin.app3d 及其 MD5 sidecar。
3. 用户设备全缓存树中若存在的四个 split-chat Bundle 二进制。
4. 剩余 cached dialect_package ZIP 的实际文件字节。
5. native launcher/ServiceDownload/WX Provider 实现或真实运行时网络请求记录。

## 下一阶段（Stage173）

基于 Stage171 的 Collect_DDZ_Device_Cache.ps1 执行设备缓存采集；拿到 pbbin 与 Bundle 二进制后，直接填充 Stage166 Detail 模板并复用 Stage144–147 UnityFS/SerializedFile/Container 解析流程，不再重复做字符串扫描或重新下载已缓存资源。
