# Stage202：实际 ZIP 解包与 OGG 时长交叉验证

## 基线与输入

- 仓库：`slabtile/qipai`，以 Stage201 为基线。
- 输入：根目录 `语音.zip`、`manhuangyouxinan_Dialect_Package.zip`、`manhuangyouxinv_Dialect_Package.zip`。
- AudioClip 数据：`analysis/stage163/DDZ_BGM_AudioClip_CatalogVoicePath_Basename_Crosswalk.csv`。
- 本阶段直接解压当前仓库的 ZIP 二进制，并读取真实 Ogg/Vorbis 页头，不只依赖资源 CSV。

## 1. ZIP / OGG 完整性

| 来源 | OGG 数量 | ZIP CRC 检查 |
|---|---:|---:|
| `语音.zip` 内嵌 HumanFemale + HumanMale | 28 | 28/28 通过 |
| `manhuangyouxinan_Dialect_Package.zip` | 95 | 95/95 通过 |
| `manhuangyouxinv_Dialect_Package.zip` | 95 | 95/95 通过 |
| **合计** | **218** | **218/218 通过** |

218 个 OGG 均能解析出 Ogg/Vorbis 页和识别头；全部为 48 kHz、单声道。时长按最后有效 granule position / sample rate 计算。

另将 Stage157 的 218 条 SHA-256 清单与 Stage164 当前 Master Index 对照：190/190 条外部 ZIP OGG SHA-256 全部一致。Stage201 使用的 Chat_N 外部文件名确实存在于两份外部 ZIP；数值命名的 1.ogg–15.ogg 和其它出牌语音文件也保留在各自资源记录中，没有将它们误当成 Chat_N。

## 2. AudioClip → OGG 候选关系及证据等级

重新从 ZIP 内容抽取 OGG 后，与 96 条 BGM AudioClip Chat_N 记录按文件名及 Catalog 路径候选表逐项交叉：

| 指标 | 数量 |
|---|---:|
| Chat_N AudioClip 记录 | 96 |
| 同名 OGG 候选关系 | 276 |
| Catalog 路径精确候选关系 | 168 |
| 仅 basename 候选关系 | 108 |
| 有精确 Catalog 路径候选的 AudioClip 记录 | 84 |

- 精确 Catalog 路径关系来自 `语音.zip` 的 28 个 HumanFemale/HumanMale 原始 OGG；比 basename-only 关系更强，但仍不是音频字节相同证明。
- basename-only 关系来自两份独立外部 95-OGG 方言包；它们与原始 OGG 是不同版本，Stage156/157 已用 CRC/SHA 证明同名不同内容。
- Chat_3、Chat_4、Chat_5 没有对应的 HumanMale/HumanFemale Catalog 精确路径 OGG；当前只有外部方言包同名候选。

## 3. OGG 时长对照

| 候选类型 | 关系数 | 差值 < 50 ms | < 100 ms | < 250 ms |
|---|---:|---:|---:|---:|
| 精确 Catalog 路径候选 | 168 | 44 | 59 | 101 |
| basename-only 候选 | 108 | 0 | 2 | 2 |

时长接近可作为转码来源候选的辅助证据；差值较大则削弱仅凭 basename 的关联。即使时长完全相同，也不能单独证明两个音频内容相同。BGM AudioClip 资源是 MP3，候选 OGG 是另一个编码/封装，仍需 PCM 波形/声学指纹或运行时选择证据才能提升置信度。

## 4. 关键结论

1. ZIP 当前内容与 Stage157 SHA-256 Manifest / Stage164 外部 OGG 二进制清单一致，218 个 OGG 的 ZIP CRC 全部通过。
2. Stage201 的 276 条候选关系可从实际 ZIP 内容重现；其中 168 条来自原始 HumanMale/HumanFemale Catalog 路径候选，108 条来自独立外部 ZIP 的 basename-only 候选。
3. 独立外部包不应作为原始 Catalog OGG 的替代版本。Stage156/157 对相同 basename 已确认 CRC/SHA 不同。
4. 目前仍不能把 BGM Bundle 的 Chat_N AudioClip 直接等同于局内 PlayChatVoiceByChatID 的播放资源；QuickChat 的 SoundID/ItemID 与 DialectItem 选择链未闭环。

## 5. GitHub 新增产物

- `tools/wxapkg/build_stage202_ogg_duration_audit.py`：基于 Python 标准库 zipfile/zlib 的 ZIP/OGG 验证与时长比较工具。
- `analysis/stage202/DDZ_Stage202_AudioClip_OGG_Duration_Crosswalk.csv`：逐 AudioClip × OGG 候选关系，附 ZIP CRC、OGG 时长、采样率/声道和证据类别。
- `analysis/stage202/DDZ_Stage202_Machine_Summary.json`：机器可读统计。
- `analysis/stage202/Stage202_阶段报告.md`：本报告。

## 6. 当前总体进度

**96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。本阶段增加了实际压缩包完整性和音频时长交叉证据，但尚未取得 QuickChat Protobuf 到实际局内资源的完整运行时映射，因此不提高总体估算。

## 7. 未完成事项与下一阶段

1. 解析 QuickChatVoiceCfg 顶层 field 2 的 1,549 条记录及其 SoundID，连接 field 3 的 127 组 Display / DialectItemID 列表。
2. 解码 ItemInfoCfg3D / UIGameDecorationCfg3D，确认 DialectItemID → 方言包路径 / PackageFileName / URL。
3. 继续追踪 ModuleBaseDDZ / ModuleInGameBase PlayChatVoiceByChatID 与 SoundUtils / ServiceDownload / Addressables 的真实资源选择链。
4. MiniGameChat 的 provider ID / plugin.js 仍待设备端 AppBrand 包采集；本阶段音频进展不能替代该工作。
5. 取得四个 split-chat Bundle 二进制，恢复其 Container、AudioClip 和资源负载。
