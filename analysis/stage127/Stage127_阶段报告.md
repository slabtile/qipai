# Stage127 BGM Bundle AudioClip 对象级提取报告

## 输入与解析结果
- Bundle：`sound_split_bgm_3_group_assets_all_bc8bd838ba74433fd6ad8eac55f990d7.bundle`
- Git Blob SHA：`18b23f9242dcf2efd64f727358ca7532aac790cd`；原始大小 2,784,676 bytes。
- UnityFS v8；Unity 2022.3.61t4；23 个压缩块、2 个节点。
- CAB：`CAB-71a1d0c5f5a66196991e6a7f0696dd30`，25,520 bytes；SerializedFile v22；MetadataSize 2797；DataOffset 2848；TargetPlatform 47；TypeTree false。
- 对象总数 113：AudioClip 112（ClassID 83），AssetBundle 1（ClassID 142）。
- AudioClip 对象均已解析出名称、采样率、声道、时长、源路径、偏移、长度和压缩格式字段。
- Resource 节点：`CAB-71a1d0c5f5a66196991e6a7f0696dd30.resource`，2,988,726 bytes。
- 所有 112 个 AudioClip 的 offset/size 连续覆盖 Resource：2,988,726 / 2,988,726 bytes；无间隙、无重叠、无未引用尾部数据。
- 所有片段均通过 MPEG Audio 帧同步头检查；首段字节为 `FF F3 40 C0`，按实际载荷封装为 MP3。Unity CompressionFormat 字段原值保留为 7，不作跨版本枚举误读。

## 导出文件
- 已导出 112 个独立 MP3，并打包为 `DDZ_BGM_AudioClips_Stage127.zip`。
- ZIP 内含 112 个 MP3 和一份对象级 Manifest；原始音频总字节数 2,988,726 bytes。
- 重名 AudioClip：Chat_405×6, Chat_8×6, Chat_2×6, Chat_403×6, Chat_407×6, Chat_5×4, Chat_406×6, Chat_6×6, Chat_9×6, MusicEx_Normal×4, MusicEx_Win×4, Chat_1×6, Chat_4×4, Chat_7×6, Chat_10×6, MusicEx_Lose×4, Chat_402×6, MusicEx_Exciting×2, Chat_401×6, Chat_404×6, Chat_3×4；输出文件名前增加三位索引，避免覆盖。
- ZIP 使用 Store 模式，不重新编码、不改变原始音频字节。

## 资源内容观察
- 代表性名称：Chat_405、Chat_8、MusicEx_Bridge。
- Bundle 名称虽含 `bgm`，但内容混合聊天音效与音乐片段，不应将全部 112 条误标为背景音乐。
- 声道/采样率：1 channel / 44100 Hz；时长范围 0.648–120.000 秒。

## 尚未完成
1. Catalog 剩余分组的通用 Key / InternalId / Provider / Dependency 结构解码。
2. 解析 AssetBundle.m_Container，恢复对象路径与 Bundle 内部资源名的正式映射。
3. 对 Stage124 的 6 个 Bundle 复用本阶段解析器提取独立 AudioClip。
4. 与 19,977 个已有音频按内容哈希去重，回填 Master Manifest。
5. 补齐 QuickChat 与动态 BGM 的运行时下载 URL，并在独立播放器中完整解码试听验证。

## 进度估算
- 音频地址与 Bundle 映射子任务：约 **64%**（工程范围加权估算；不是运行时等价率或交付完成率）。
- 斗地主深度还原工程总体：约 **80%**（工程范围加权估算；不是运行时等价率或最终交付完成率）。
