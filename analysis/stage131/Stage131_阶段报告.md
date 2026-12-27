# Stage131：QuickChat / 聊天语音路径盘点与资源缺口定位

## 本阶段工作

沿用 Stage130 的 Catalog 候选清单，进一步把 Catalog 中全部 voice 路径展开，识别 Chat_N 音频路径、方言包路径及四个 split-chat Bundle 的精确候选名称。目标是先建立可复核的路径级清单，避免把路径名误认为已经恢复的运行时 URL 或 Bundle 对象映射。

## 输入与仓库核查

- `analysis/stage125/DDZ_Catalog_AudioPath_Index.csv`：3,488 条路径索引。
- `analysis/stage125/DDZ_Catalog_BundleName_Index.csv`：2,985 条 Bundle 索引。
- `audio_download_report.json`：194 个 URL，172 个 dialect_package、22 个 direct_audio_file；cached 194、failed 0，提取音频总数 19,977。
- 仓库根目录递归树：存在 `sound_split_bgm_3_group_assets_all_bc8bd838ba74433fd6ad8eac55f990d7.bundle`，未发现四个 split-chat Bundle 的二进制文件；本阶段不能对它们执行 SerializedFile / m_Container 解析。

## 路径级结果

- Catalog voice 路径共 **1238** 条。
- 文件名符合 `Chat_<数字>.ogg` 的路径共 **380** 条。该集合包含基础男女声、方言包、动态套装等多个目录，不能整体等同于 QuickChat。
- 分类计数：
  - playing_dlc_voice: 236
  - base_female_voice: 230
  - base_male_voice: 215
  - other_voice: 214
  - dynamic_suit_dialect: 114
  - special_character_voice: 102
  - regional_dialect: 68
  - root_chat_voice: 19
  - human_male_dialect: 14
  - human_female_dialect: 14
  - baohuang_voice: 12
- 四个 split-chat Bundle 已从 Catalog 中精确定位，分别为 man_1、man_2、woman_1、woman_2；清单记录其 Catalog offset 与原始名称。

## 关键发现与边界

1. `Chat_N.ogg` 是路径命名模式，不是足以确认 QuickChat 语义的证据；必须结合聊天短语配置、音频事件 ID、运行时调用点确认。
2. `HumanMale_Dialect_Package` 与 `HumanFemale_Dialect_Package` 各有 14 条 Catalog 路径，与下载报告中对应两个包各提取 14 个文件的数量吻合。这是路径/数量交叉印证，不代表逐文件 SHA-256 已验证。
3. 下载报告的 172 个 dialect_package 与 22 个 direct_audio_file 均已缓存；Stage131 不重复下载这些 URL。
4. 根目录现有两个 manhuang 方言 ZIP 属于独立方言资源，不可据此声称四个 split-chat Bundle 已取得。
5. Catalog Path 索引与 BundleName 索引为独立列表；没有对象级引用、Catalog Key/InternalId 或依赖关系证据时，不按相邻行或 offset 猜测归属。
6. 本阶段没有新增 AudioClip 导出、没有伪造 Bundle m_Container 映射，也没有把路径清单标记为下载完成。

## 新增交付

- `DDZ_Catalog_VoicePath_Inventory.csv`：1238 条 voice 路径分类索引。
- `DDZ_Catalog_ChatClip_Path_Index.csv`：380 条 Chat_N 路径专项清单。
- `DDZ_SplitChat_Bundle_Targets.csv`：四个 split-chat Bundle 的精确目标名及 Catalog offset。

## 进度估算

- 音频地址与 Bundle 映射子任务：约 **74%**（工程范围加权估算；不是运行时等价率或交付完成率）。
- 斗地主深度还原工程总体：约 **83%**（工程范围加权估算；不是运行时等价率或最终交付完成率）。

## 未完成事项

1. 从原始资源归档或用户上传的完整资源包中取得四个 split-chat Bundle 二进制；当前 GitHub 根目录没有这些文件。
2. 解析四个 Bundle 的 SerializedFile、AudioClip、Resource offset/size 与 AssetBundle.m_Container。
3. 解码聊天短语/QuickChat 配置，建立 phrase ID -> AudioClip -> Bundle -> Catalog Key -> InternalId 的证据链。
4. 解码 Provider 与依赖关系，恢复可验证的运行时 URL。
5. 对新导出音频与 Stage127、Stage128 及 19,977 个既有文件执行 SHA-256 去重，回填 Master Manifest。

## 下一阶段

Stage132：优先检查已缓存的方言 ZIP、语音 ZIP 与原始 ddz.zip 的文件清单，构建归档内部文件 -> Catalog voice path 的逐文件交叉索引；随后再尝试定位 split-chat Bundle 的来源。不得重复下载已缓存 URL。
