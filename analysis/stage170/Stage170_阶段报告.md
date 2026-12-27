# Stage170 阶段报告：18 个设备缓存 Bundle 的 Catalog Token 与候选 m_Name

## 本阶段完成

把 Stage169 已确认存在于设备快照的 18 个 Bundle 文件名，在原始 Catalog 二进制中逐一定位，并按 Stage147 已验证的 BGM 规则读取紧邻的 32 位 Token。

## 结果

- 设备 Bundle：18 个。
- 在 Catalog 中精确定位：18/18。
- 找到相邻 32hex Token：18/18。
- 对应 BundleDeps key：13/18。

## 解释边界

- BGM 样本已验证 Catalog 相邻 Token + .bundle 等于 AssetBundle 对象 m_Name。
- 对这 18 个 Bundle，目前只生成候选 m_Name；必须拿到实际 Bundle 二进制后逐个读取 AssetBundle 对象，才能确认模式是否对所有组成立。
- numeric_after_token 字段保留原始数值，当前语义未知，不把它误称为 BundleSize 或 CDN 文件长度。

## 新增文件

- DDZ_DeviceBundle_CatalogToken_Candidate_mName.csv：18 个设备缓存 Bundle 的 Catalog offset、相邻 Token、候选 m_Name 和 BundleDeps key。
- Stage170_阶段报告.md。

## 进度估算

- 设备 Bundle → Catalog Token 候选映射：**100%**（当前 18 个快照项）。
- Token → 实际 AssetBundle m_Name 二进制验证：**5%**（仅 BGM 样本已验证）。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 从设备提取 18 个 Bundle，验证各自 m_Name 与候选 Token 是否一致。
2. 获取四个 split-chat Bundle 二进制并验证其候选 m_Name。
3. 获取 QuickChatVoiceCfg 与 UIGameDecorationCfg3D 原始 pbbin。
4. 恢复 native WX Provider/launcher URL。
5. 扩展 172 个方言包 ZIP 的 SHA256 Master Manifest。
