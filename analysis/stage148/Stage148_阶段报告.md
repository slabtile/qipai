# Stage148 阶段报告：四个 split-chat AssetBundle 内部名称候选验证

## 本阶段完成

将 Stage147 已验证的 BGM 规律（Catalog 相邻 Token = AssetBundle 对象 m_Name 去掉 .bundle 后的 32 位标识）应用到四个 split-chat Catalog 记录，并检查 Catalog 二进制、下载日志和当前仓库文件树。

## 四个候选内部名称

- sound_split_chat_man_1_group_assets_all_53a2207be19bcf53c2cdd5467277e9d7.bundle
  - Catalog Token：`45fc0991b0c7af5fb0ec411d6556a9f4`（偏移 1062865）
  - 候选 AssetBundle m_Name：`45fc0991b0c7af5fb0ec411d6556a9f4.bundle`
- sound_split_chat_man_2_group_assets_all_09f6497cfe6e6bd01353713a6868867e.bundle
  - Catalog Token：`c7ddb40d84b64a36cd8ab9acbb9fc8f6`（偏移 1063064）
  - 候选 AssetBundle m_Name：`c7ddb40d84b64a36cd8ab9acbb9fc8f6.bundle`
- sound_split_chat_woman_1_group_assets_all_9b0e17a82485ac164935cebcc96c5e2b.bundle
  - Catalog Token：`893bcabc55b95df23aa275c3d1d5843e`（偏移 1063265）
  - 候选 AssetBundle m_Name：`893bcabc55b95df23aa275c3d1d5843e.bundle`
- sound_split_chat_woman_2_group_assets_all_835e79ec1da4304f2a913de33e5048ef.bundle
  - Catalog Token：`07a17e597e30464225d626a2f5b31d11`（偏移 1063466）
  - 候选 AssetBundle m_Name：`07a17e597e30464225d626a2f5b31d11.bundle`

## 检查结果

- 四个 32 位 Token 均在 Catalog 原始二进制中精确定位。
- 四个候选名称（Token + .bundle）均未作为完整字符串出现在 Catalog 二进制中。
- 四个 Token 和原始 split-chat Bundle 名均未在 audio_downloader.log 中出现。
- 当前 GitHub 仓库文件树仅有 1 个 .bundle 二进制：`sound_split_bgm_3_group_assets_all_bc8bd838ba74433fd6ad8eac55f990d7.bundle`。
- 四个 split-chat Bundle 的二进制仍未在仓库中找到。

## 结论与置信度

Stage147 的 BGM 样本证明：BGM Catalog 记录中的相邻 Token 与其 AssetBundle 对象 m_Name 的 32 位部分完全一致，后缀为 .bundle。

因此四个 split-chat Token + .bundle 是有依据的**候选内部名称**，可用于后续归档、缓存和下载日志检索；但因为没有 split-chat 二进制，尚不能宣称它们已经被实际 AssetBundle m_Name 验证，也不能把它们当作可直接访问的 CDN URL。

## 新增文件

- `DDZ_SplitChat_InternalName_Candidate_Validation.csv`：四个 split-chat Token、Catalog 偏移、候选 m_Name 和可用性检查。
- `Stage148_阶段报告.md`。

## 进度估算

- 四个 split-chat 候选内部名称定位子任务：**100%**（候选生成与 Catalog 偏移验证；不是二进制实证）。
- split-chat 二进制获取与对象映射子任务：**35%**。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 取得四个 split-chat Bundle 二进制，确认 m_Name 是否分别等于候选名称。
2. 用 Stage144–147 解析器恢复四个 Bundle 的 UnityFS、SerializedFile、Container 和 AudioClip。
3. 追踪 WXAssetBundleProvider 与 launcher/native 下载层，恢复真实 CDN host 和 URL。
4. 恢复 QuickChatVoiceCfg 的实际配置记录，完成 Chat ID → Container key → AudioClip 的全链路映射。
5. 解开语音.zip 内嵌方言 ZIP，做资源内容哈希去重。

## 下一阶段（Stage149）

重点转向寻找 split-chat Bundle 的真实下载来源：分析 ModuleBase 的路径初始化、Catalog InternalId、launcher.downloadCatalog 与 MinaDownloadHelper 的关联，并对仓库已有下载日志/报告中的 URL、缓存键和资源请求记录做精确检索。若仍没有二进制，明确列出缺失的唯一输入，不重复下载已完成的 194 个资源任务。
