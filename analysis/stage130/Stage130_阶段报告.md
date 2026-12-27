# Stage130：Catalog 音频 Bundle 全量候选清单与解析优先级

## 本阶段目标

在 Stage129 已完成单个 BGM Bundle 的正式 `m_Container -> AudioClip` 映射后，先对 Catalog 中所有音频相关 Bundle 做全量盘点，形成可追踪的多 Bundle 解析队列，避免只围绕已上传的单个 Bundle 工作。

## 输入与核对

- Catalog Bundle 索引：`analysis/stage125/DDZ_Catalog_BundleName_Index.csv`（2,985 条）。
- Catalog 音频路径索引：`analysis/stage125/DDZ_Catalog_AudioPath_Index.csv`（3,488 条）。
- Stage126 已有 Spine 音频与 Bundle 对照：`analysis/stage126/DDZ_Catalog_SpineAudio_BundleMapping.csv`。
- Stage127 BGM AudioClip Manifest：112 条。
- Stage129 BGM `m_Container` 正式映射：112 条，112/112 对应成功。

## 盘点结果

从 2,985 条 Bundle 索引中按 audio/sound/bgm/music/voice/chat 关键字筛出 70 个候选：

| 分组 | 候选数 |
|---|---:|
| sound_split_bgm | 5 |
| sound_split_chat | 4 |
| sound_split_ingame | 21 |
| sound_split_others | 1 |
| playingdlc_audio | 29 |
| chat_related | 8 |
| autochess_audio | 2 |
| **合计** | **70** |

其中 Catalog 标记为 `audio-related` 的 58 个，另有 12 个因名称包含 chat/audio 相关关键词而纳入人工核验候选。名称命中只代表候选，不代表已证明 Bundle 内一定含 AudioClip。

## 本阶段交付

- `DDZ_Catalog_AudioBundle_Candidate_Inventory.csv`：70 条候选清单，保留 Catalog offset、原始 category、Bundle 名称、候选分组、状态、优先级和证据说明。
- 对 Stage129 已完成的 `sound_split_bgm_3` 明确标记完成；其余均标记为待解析，不将 Catalog 分类误当作对象级映射结果。
- 优先级：聊天语音 Bundle（P0），其余 BGM / In-game 声音 Bundle（P1），玩法 DLC 音频（P2），其他 chat/audio 命名候选（P3）。

## 重要边界

- Catalog 的 BundleName 索引与 AudioPath 索引是两组独立索引；不能仅凭 CSV 行号或相邻 offset 推断某条音频路径属于某个 Bundle。
- Stage126 的 Spine 映射是基于名称/路径的专门关联，不可直接推广为全部 Bundle 的依赖关系。
- 本阶段没有访问/解包未上传的 Bundle 二进制，因此没有伪造其 `m_Container`、AudioClip 数量、地址或下载 URL。
- QuickChat / 动态 BGM 的运行时 URL 仍需从 Catalog key、InternalId、Provider、依赖表及客户端加载路径交叉验证。

## 进度估算

- 音频地址与 Bundle 映射子任务：约 **72%**（工程范围加权估算；不是运行时等价率或交付完成率）。
- 斗地主深度还原工程总体：约 **82%**（工程范围加权估算；不是运行时等价率或最终交付完成率）。

## 未完成事项

1. 获取并解析剩余 4 个 sound_split_bgm Bundle，建立对象表、Resource 切片和 `m_Container` 映射。
2. 解析 4 个 sound_split_chat Bundle，重点还原 QuickChat 语音与资源 key 的关系。
3. 解析 21 个 sound_split_ingame 与 1 个 sound_split_others Bundle。
4. 逐步扩展到 29 个玩法 DLC 音频候选 Bundle，并核实 8 个 chat 相关候选的实际对象类型。
5. 解码 Catalog 的 Key / InternalId / Provider / Dependency 结构，关联运行时资源地址。
6. 对新增片段与 Stage127、Stage128 及既有 19,977 个文件执行 SHA-256 内容去重，回填 Master Manifest。

## 下一阶段

Stage131：优先解析 `sound_split_chat_man_1`、`sound_split_chat_man_2`、`sound_split_chat_woman_1`、`sound_split_chat_woman_2` 四个聊天语音 Bundle。以二进制实际可用性为前提，先完成对象表与容器映射，不重下已完成方言包。
