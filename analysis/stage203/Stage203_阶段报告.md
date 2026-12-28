# Stage203：真实 QuickChat 配置解码与方言语音资源交叉还原

## 本阶段完成

以 Stage202 为基线，直接解析资料库中已归档的 `Device_Cache_Targeted_Collection.zip`、设备缓存快照及 `ddz.zip`，恢复 QuickChat 真值配置、DialectItem 资源扩展和游戏运行时资源选择路径。没有重复下载已完成的 194 个语音缓存任务。

完整可复现产物包：`DDZ_Stage203_Complete_Analysis.zip`（含三个 Python 脚本、逐项 CSV、机器摘要和本阶段详细报告；不含原始 PBBIN 文件及 5MB 全量 ItemInfo 中间表）。

## 1. 原始资料与完整性

定向缓存 ZIP SHA-256：

`ca9f5fccf77c6a0634323f5f4e2305df948a8a7b2ed3b0d3e7c2350566465084`

ZIP CRC 校验通过。四份原始配置：

| 文件 | 字节数 | SHA-256 | MD5 sidecar |
|---|---:|---|---|
| QuickChatVoiceCfg.pbbin.mina | 116,008 | `06f434c43cdaf6ba7071cff2d77ad3935078bf4f258fa20738c73e39228a8d67` | 无 |
| ItemInfoCfg3D.pbbin.app3d | 2,021,264 | `88ff6ca9d20ce5d997c99fb3c40e604804a7242fe76af0fa0c0d9d1c6a48a1a1` | 匹配 |
| ItemInfoCfg3D.pbbin.mina | 3,121,660 | `29c9fd7189631398ee8b1d6e02899fea4475571f4af45f9b27cadc0072e98fed` | 无 |
| UIGameDecorationCfg3D.pbbin.app3d | 258,806 | `af5d60a69506acce2adc0155e2673aa0ba74b57f1bf361952a1caefda7b45f9c` | 匹配 |

`ddz.zip` 中 51/51 个 WXAPKG 验证通过，共 147 个成员。修正了 WXAPKG 索引终止位置：应按 `14 + index_length` 计算，而不是旧实现的 `18 + index_length`。

## 2. QuickChat 真值表

| Root Field | 表 | 行数 |
|---:|---|---:|
| 1 | CQuickChatTag | 7 |
| 2 | CQuickChatDetail | 1,549 |
| 3 | CQuickChatDisplay | 127 |
| 4 | CShopQuickChat | 12 |
| 5 | CAvatarGameActionQuickChat | 1 |
| 6 | CSpecialSceneQuickChatDisplay | 2 |
| 7 | CPartyQuickChatDisplay | 36 |
| 8 | CClassicQuickChatDisplay | 1 |
| 9 | CFarmQuickChat | 1 |

CQuickChatDetail 有 1,548 个非空唯一 ID，另有 1 条记录没有显式 ID（保留为空，不伪造为 0）；SoundID 有值 1,503 条、空值 46 条；CDNDownloadPath 1,549 条全部为空。127 条 CQuickChatDisplay 展开成 3,021 条 SituationID / DialectItemID / QuickChatID 关系，覆盖 125 个 SituationID 和 185 个不同 DialectItemID。

与 Stage179 原始导出核对：两边 1,548 个有 ID 的记录完全对应；文本差异 0，SoundID 差异 0，任一方向缺失 ID 0。

## 3. DialectItem 资源配置

UIGameDecorationCfg3D 的方言扩展解出 171 个唯一 ItemID：
- 旧式 OGG ZIP downloadUrl：168 条；
- Mina/MP3 minaDownloadUrl：57 条；
- 同时具有两种 URL：57 条；
- 仅旧式 OGG URL：111 条；
- 没有可识别下载 URL：3 条。

Display 涉及 185 个 ItemID，其中 164 个能找到 UGD dialect 记录，21 个没有。

ItemInfo 中名称含“语音包”的唯一 ID 共 160 个：159 个出现在 app3d ItemInfo，160 个出现在 mina ItemInfo，153 个具有 UGD 资源扩展记录。

## 4. 关键目标：32014156「语音包·英雄卡白泽」

`ItemInfoCfg3D.pbbin.mina` 中确认 ItemID 32014156，名称为“语音包·英雄卡白泽”，描述“典藏英雄卡 白泽 语音包”；它不在 app3d ItemInfo，也没有出现在当前 UGD 的旧式 OGG 扩展表中。

QuickChatVoiceCfg 的 SituationID 4024 将 18 条 QuickChat 关联到 32014156：
- QuickChat 21001–21011 的 SoundID 明确为 0–10，均标记 isAudition=true；
- QuickChat 86、88 的 SoundID 分别为 86、88，但 isAudition=false；
- QuickChat 82 的 SoundID 为 82，isAudition=false；
- QuickChat 22–25 的详情存在但 SoundID 为空。

**重要运行时修正：** GameBase 的 Q1a 预览函数在详情存在时使用 SoundID；若 SoundID 为空，parseInt 结果为 NaN，不会回退到 QuickChatID。因此 22–25 不可直接推断成 Chat_22–Chat_25。

## 5. 默认 URI、散落 MP3 与专属包必须分开

GameBase 的 G8a 默认表有 74 个 Man key、74 个 Woman key（148 行、74 个 SoundID）。缓存快照里有 7 个散落 `res/Sound/{Man|Woman}/chat_N.mp3` 文件、4 个唯一 SHA-256。Chat_82/86/88 的 Man/Woman 副本内容哈希一致；Chat_86/88 没有默认 G8a key。

这些散落 MP3 不等于 32014156 的专属方言包音频。自定义方言播放使用 H5 动态配置中的 PackageFileName/DownloadUrl；下载后解压到 `engine-cache/<PackageFileName>/`，路径形如 `{Man|Woman}/Chat_N.mp3`。

## 6. 新发现的关键配置缺口

GameBase 源码还加载配置 ID 810：`GameDecorationNewCfg_H5.json`。initDecorationCfg 将配置项写入 `Gc.rHa`；`g.Sm()` 按 ItemID 或 DecorationItemID 查找记录，试听分支从结果读取 PackageFileName / DownloadUrl。

当前 `Device_Cache_Targeted_Collection.zip` 和 `Device_Cache_Collection.zip` 都没有这份 JSON。因此目前**尚不能确定** 32014156 的真实 PackageFileName、DownloadUrl、EffectFiles，也不能把散落 MP3 定性为白泽专属包。

另有旧 ID 32014066“语音包·白泽”（不是 32014156），它有旧式 OGG 包配置 `Sound/baize_Dialect_Package`。两个 ID 不同，资源版本也不同，不能混为同一个语音包。

## 7. 尚未取得的音频二进制

当前设备 Bundle 快照包含 18 个 Unity AssetBundle，但没有 BundleGameCommon 音频 Bundle，也没有四个 split-chat 音频 Bundle。G8a 的 URI 只证明源码引用路径，不能证明对应 MP3 负载已经取得。

## 8. Stage203 产物

完整 ZIP 包包含：
- `build_stage203_config_crosswalk.py`
- `build_stage203_runtime_audio_map.py`
- `unpack_wxapkg_for_stage203.py`
- 原始配置哈希清单、Protobuf 根表/Detail/Display 解码结果；
- DialectItem → QuickChatID → SoundID 关系、UGD 资源扩展和 ItemInfo 语音包目录；
- G8a URI、SoundID URI crosswalk、预览映射、MP3 哈希清单；
- 32014156 专项解析、运行时证据、剩余配置缺口和机器摘要。

## 9. 总体进度与下一阶段

**总体进度保持 96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或交付完成率）。已闭合真实 QuickChat PBBIN → Detail.SoundID → 默认 G8a URI；32014156 的自定义 H5 包配置、专属 engine-cache 音频、BundleGameCommon 负载和 split-chat Bundle 仍未闭环。

下一阶段优先：
1. 定向获取 GameDecorationNewCfg_H5.json（配置 ID 810），查询 ItemID/DecorationItemID=32014156 的真实 PackageFileName、DownloadUrl、EffectFiles；
2. 取得对应 engine-cache ZIP/解压目录并核验 Chat_0–10.mp3；
3. 获取 BundleGameCommon 音频 Bundle 与四个 split-chat Bundle；
4. 完成 Container → PathID → AudioClip → 原始字节以及 QuickChat SoundID 的最终交叉验证；
5. 继续追踪 DownloadDialect、ServiceDownload、Addressables provider / native URL 解析。
