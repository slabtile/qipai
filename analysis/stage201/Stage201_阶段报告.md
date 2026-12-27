# Stage201：Chat_N AudioClip 与已提取 OGG 文件交叉映射

## 基线与输入

- 仓库：`slabtile/qipai`，以 Stage200 为基线。
- 输入 1：`analysis/stage163/DDZ_BGM_AudioClip_CatalogVoicePath_Basename_Crosswalk.csv`。
- 输入 2：`analysis/stage164/DDZ_Audio_Resource_Master_Index.csv`。
- 不重复下载 194 个设备缓存文件，不重新提取已经归档的语音 ZIP。
- 本阶段仅使用现有 CSV 清单与哈希元数据，所有路径/文件名候选均保留证据等级，不把 basename 匹配当成二进制相同。

## 1. 交叉映射方法

1. 从 Stage163 选取 `clip_name` 严格符合 `Chat_[数字]` 的 AudioClip 记录。
2. 从 Stage164 选取 `record_type=DialectZip_OGG` 的已提取 OGG 记录。
3. 以 `AudioClip.clip_name + ".ogg"` 与 OGG `file_name` 做大小写不敏感 basename 对齐。
4. 再将 OGG 的 `resource_path` 与 Stage163 同一 AudioClip 的 `catalog_voice_paths` 候选路径列表逐字比较。
5. 输出两种明确分类：
   - `exact_catalog_path_candidate`：OGG 路径精确出现在该 AudioClip 的 Catalog 路径候选列表中。
   - `basename_only_candidate`：只有文件名相同，路径没有精确出现在候选路径中。

## 2. 结果

| 指标 | 结果 |
|---|---:|
| Chat_N AudioClip 记录 | 96 |
| 不同 Chat_N 名称 | 17 |
| 已提取方言 OGG 文件 | 218 |
| OGG 不同 basename | 102 |
| 新增候选对应关系 | 276 |
| 有精确 Catalog 路径候选的 AudioClip 记录 | 84 |
| 只有 basename 候选、无精确 Catalog 路径的记录 | 12 |
| 没有任何同名 OGG 候选的 AudioClip 记录 | 0 |

候选关系分布：

| 来源归档 | 对应关系数 |
|---|---:|
| `语音.zip::HumanFemale_Dialect_Package.zip` | 84 |
| `语音.zip::HumanMale_Dialect_Package.zip` | 84 |
| `manhuangyouxinan_Dialect_Package.zip` | 54 |
| `manhuangyouxinv_Dialect_Package.zip` | 54 |

276 条关系中，168 条为精确 Catalog 路径候选（84 条 AudioClip × 男女各一个），108 条为 basename-only 候选（两个外部方言包各 54 条）。

## 3. 新发现：12 条路径候选缺口集中在三个 Chat ID

12 条无精确 Catalog 路径候选的 AudioClip 记录只涉及：

- `Chat_3`：4 条 AudioClip 记录；
- `Chat_4`：4 条 AudioClip 记录；
- `Chat_5`：4 条 AudioClip 记录。

这 12 条只在 `manhuangyouxinan_Dialect_Package.zip` 与 `manhuangyouxinv_Dialect_Package.zip` 中找到 basename 候选；在本阶段使用的 218 个 OGG 元数据中，没找到对应的 `Sound/Man/`、`Sound/Woman/` 或 HumanMale/HumanFemale 精确路径文件。

这说明外部男女方言包为 Chat_3/4/5 提供了值得优先验证的候选资源，但仍不能证明它们就是这 12 个 AudioClip 的实际二进制来源。

## 4. 证据边界与不能宣称的内容

- 218 个 OGG 全部有 SHA-256 和大小信息，但现有 OGG 清单没有时长字段（0/218 有可用时长）。
- Stage163 的 AudioClip 记录有时长和资源偏移/大小，但当前交叉表没有 AudioClip 负载 SHA-256。
- 因此无法用现有清单进行字节级比较，也不能用 OGG 时长进一步消歧。
- `exact_catalog_path_candidate` 是 Catalog 路径结构证据，不等于 Unity AudioClip 的二进制负载和 OGG 文件内容一致。
- 这组 AudioClip 是 BGM Bundle 的 Chat_N 记录；它与 QuickChatVoiceCfg 的 `CQuickChatDetail.SoundID` / 局内 `PlayChatVoiceByChatID` 运行时路径尚未完成直接关联，不能将 UI/BGM 资产映射代替局内方言播放链。

## 5. GitHub 新增产物

- `tools/wxapkg/build_stage201_audioclip_ogg_crosswalk.py`：可复现生成器。
- `analysis/stage201/DDZ_Stage201_AudioClip_DialectOGG_Crosswalk.csv`：276 条候选对应关系，保留来源、路径、大小、SHA-256 与证据类别。
- `analysis/stage201/DDZ_Stage201_Machine_Summary.json`：机器可读统计。
- `analysis/stage201/Stage201_阶段报告.md`：本报告。

## 6. 当前总体进度

**96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。本阶段把现有 AudioClip 与 OGG 清单做成可审计的交叉映射，发现 12 条特定 Chat ID 的路径候选缺口，但尚未取得音频二进制等价证据，因此不提高总体估算。

## 7. 未完成事项与 Stage202

1. 取得可用于解析的 BGM Bundle / AudioClip payload 二进制，抽取 96 条 Chat_N AudioClip 的真实音频数据，至少对 Chat_3/4/5 的候选进行内容级比对。
2. 对 218 个 OGG 补齐媒体参数/时长，然后再把 duration 作为辅助匹配特征（不能单独作为内容相同证明）。
3. 取得并解码实际 QuickChatVoiceCfg Protobuf 快照，补足 CQuickChatDetail.ID → SoundID 的具体值；将 1,549 条 QuickChat 记录、127 组 Display 配置和资源候选关系合并。
4. 与 Stage134 的 PlayChatVoiceByChatID 运行时分支、DialectItemID/VoicePack 选择路径建立实际数据交叉关系。
5. AppBrand 69 个包的补采与 MiniGameChat provider 定位仍独立待设备执行，不因本阶段音频交叉映射而视为完成。
