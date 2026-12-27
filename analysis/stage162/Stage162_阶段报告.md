# Stage162 阶段报告：原始 Catalog 方言包与外部 95-OGG 语音包来源区分

## 本阶段完成

基于 Stage157 的 218 条 OGG SHA256 Master Manifest，将语音.zip 内嵌的 HumanMale/HumanFemale 包与单独上传的 manhuangyouxinan/manhuangyouxinv 两个 95-OGG 包按路径、文件名和内容哈希区分。

## 归档来源分类

- 语音.zip 内嵌 HumanMale/HumanFemale：28 个 OGG，28/28 与 Catalog VoicePath 完整路径匹配，是本次已验证的原始 Catalog 语音资源。
- manhuangyouxinan_Dialect_Package.zip：95 个 OGG，0 个完整路径匹配 Catalog VoicePath。
- manhuangyouxinv_Dialect_Package.zip：95 个 OGG，0 个完整路径匹配 Catalog VoicePath。
- 两个外部包与语音.zip 的 14 个同名 Chat_N 文件均 CRC32 不同，不能替换原始 Catalog 音频。

## 出牌语音 basename 对照

- 两个外部 95-OGG 包中，34 个文件名与 Stage154 的 PlayCardVoiceFileNames 有重合。
- 这些仅是 basename 级匹配，路径不属于 Catalog 中对应的 Sound/Man 或 Sound/Woman 目录；不能认定为原游戏同一资源。

## 结论

语音.zip 内嵌的 28 个 OGG 应保留为原始 Catalog 语音资源；manhuangyouxinan/manhuangyouxinv 两个 95-OGG 包应归类为独立外部语音素材。它们可以作为用户 Windows 棋牌合集的备用配音素材，但不能当作原始斗地主资源的重复副本或缺失文件补丁。

## 新增文件

- DDZ_Voice_Archive_Source_Role_Crosswalk.csv：三个归档组的来源/路径/哈希分类。
- DDZ_External95Package_PlayCardVoice_Basename_Crosswalk.csv：外部 95-OGG 包与 PlayCardVoiceFileNames 的 basename 级交叉。
- Stage162_阶段报告.md。

## 进度估算

- 已上传语音 ZIP 来源身份分类子任务：**100%**。
- 原始 Catalog 语音与外部素材混淆排除子任务：**100%**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取剩余 168+ 个 cached 方言包 ZIP 并扩展 SHA256 Master Manifest。
2. 获取 QuickChatVoiceCfg.pbbin.mina 和 UIGameDecorationCfg3D.pbbin.app3d 原始配置。
3. 获取四个 split-chat Bundle 二进制并完成 Container/AudioClip 解析。
4. 恢复 native Addressables Provider/launcher 的真实 URL。
5. 将原始 OGG、BGM MP3、split-chat Bundle 与 QuickChat 配置 ID 建立统一关系。

## 下一阶段（Stage163）

继续从已确认的 28 个原始 OGG 和 112 个 BGM AudioClip 中提取可验证的资源命名/路径关系，完善 Master Manifest 的统一资源类型字段；同时检查 Catalog 的方言包目录是否存在非 Chat_N 的出牌语音文件名。
