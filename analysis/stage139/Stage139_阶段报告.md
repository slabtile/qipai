# Stage139 阶段报告：四个 split-chat Bundle 的 Catalog 记录定位

## 本阶段完成

直接解析原始 Catalog 二进制的 BundleName 字符串记录区，逐字节定位四个 split-chat Bundle，并与 Stage125 的 BundleName Index 逐项核对。另以已知 BGM Bundle 作为对照。

## 精确结果

| Bundle | Catalog 字符串偏移 | 名称长度 | 相邻 32 位十六进制 Token |
|---|---:|---:|---|
| `sound_split_bgm_3…bc8bd838ba74433fd6ad8eac55f990d7.bundle` | 1062564 | 74 | `7491e9ae2dba37b96288024f8f26df8f` |
| `sound_split_chat_man_1…53a2207be19bcf53c2cdd5467277e9d7.bundle` | 1062758 | 79 | `45fc0991b0c7af5fb0ec411d6556a9f4` |
| `sound_split_chat_man_2…09f6497cfe6e6bd01353713a6868867e.bundle` | 1062957 | 79 | `c7ddb40d84b64a36cd8ab9acbb9fc8f6` |
| `sound_split_chat_woman_1…9b0e17a82485ac164935cebcc96c5e2b.bundle` | 1063156 | 81 | `893bcabc55b95df23aa275c3d1d5843e` |
| `sound_split_chat_woman_2…835e79ec1da4304f2a913de33e5048ef.bundle` | 1063357 | 81 | `07a17e597e30464225d626a2f5b31d11` |

- 四个 split-chat 名称都能在 Catalog 原始二进制中找到。
- 四个名称都与 Stage125 BundleName Index 的 offset 精确吻合。
- 每条名称记录后面均有长度字段 `0x20`，随后是 32 位十六进制 token。
- BGM 对照项也呈现相同的记录形态。

## 结构观察（暂定）

名称前方可见长度字段（十进制 79/81），前后还存在若干 32-bit 值与疑似对象指针。名称之后的 32 字符 token 在五条记录中均符合十六进制字符集。

**重要限制：** 目前只能将其称为“相邻 32 位十六进制 Token”。尚未证明它是 MD5、Bundle 内容哈希、缓存 key、InternalId 片段或下载校验值；不能直接据此构造 URL。

## 对项目的意义

此前“仓库没有 split-chat 二进制文件”仍然成立，但现在已经有了四个 Bundle 在 Catalog 内的精确序列化记录位置，以及各自紧邻的 token。下一阶段可以沿记录内的对象引用/偏移追踪 ProviderData 与 InternalId，而不是继续全文件字符串搜索。

## 新增文件

- `DDZ_Catalog_SplitChat_Bundle_Record_Probe.csv`：4 个聊天 Bundle + 1 个 BGM 对照项。
- `Stage139_阶段报告.md`。

## 进度估算

- 四个 split-chat Bundle 的 Catalog 记录定位子任务：**100%**（仅名称记录及邻接 token 定位）。
- InternalId / ProviderData / 下载 URL 还原子任务：**40%**。
- 项目总体工程范围加权估算：**91%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 解释相邻 token 的语义并验证其是否与 Bundle 文件内容哈希对应。
2. 解码名称记录前后的对象引用、索引表和 ProviderData。
3. 恢复 WXAssetBundleProvider 的 URL 拼接/缓存逻辑。
4. 获取四个 split-chat Bundle 二进制并导出 AudioClip 映射。
5. 恢复 QuickChatVoiceCfg / UIGameDecorationCfg3D 实际配置数据，完成 QuickChat ID 到语音资源的映射。

## 下一阶段（Stage140）

对四个 split-chat 记录及 BGM 对照记录做邻接指针追踪：以记录中的指针值作为 Catalog 偏移候选，检查它们是否落在 Provider 类型表、InternalId 字符串表或索引表；再与已知 BundleName、路径字符串记录进行交叉验证。只有在多个样本结构一致时才确认字段含义。
