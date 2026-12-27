# Stage180：wxapkg 主包/分包识别与 QuickChat 音频源码映射

## 输入
复用已归档 `ddz.zip`（51 个 wxapkg）和设备采集包中的 QuickChatVoiceCfg / MP3；不重复采集设备，不访问聊天数据库、联系人或个人媒体。并与仓库 Stage132/134/135 既有产物交叉核对。

## wxapkg 解析
实证格式：`0xBE` magic、offset 1 info、offset 5 big-endian index_length、offset 9 data_length、offset 13 `0xED`、offset 14 member count，之后为 name length / UTF-8 path / absolute offset / size。验证 index 长度、数据长度（成员 size 总和）、路径唯一、安全路径、成员区间无越界且互不重叠。

- 51/51 包解析成功，0 个错误，共 147 个成员。
- 主包：`_468376753_481.wxapkg`，90 个成员，含 app-config.json、game.js、assets/BundleDeps.json。
- app-config 声明 138 个 subPackages；当前 ZIP 中匹配 45 个分包 game.js。
- BundleDeps 含 629 个 bundle 项、62 个 module dependency 名称；当前模块包中有 6 个直接匹配。
- 4/4 插件包 provider 与 app-config.gamePlugins 精确匹配：qq-wxa-plugin 1.0.8、UnityPlugin 1.2.79、MiniGamePCHighPerformance 0.0.27、MiniGameCommon latest。
- 重点模块包：ModuleBaseDDZ `_-540842315_481.wxapkg`、ModuleCardAlgorithm `_-1081621921_481.wxapkg`、ModuleCardAlgorithmBase `_1481313678_481.wxapkg`、ModuleInGameBase `_-1565087784_481.wxapkg`、ModuleOutGame `_1212887198_481.wxapkg`、GameBase `_1252569603_481.wxapkg`、OutGameUI `_466078532_481.wxapkg`。

## QuickChatVoiceCfg schema
与 Stage135 schema 对照后，顶层字段确认如下：
| field | message | records |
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

CQuickChatDetail 字段：xc=ID、Text=文本、Q_d=TextPc、Qgd=SoundID、Zib=TagName、wa=versionRanges、nU=versionRangesPc、pZd=SceneLimited、gwd=isAudition、iTd=CDNDownloadPath。1,549 条中 isAudition=true 1,494、false 55；SoundID 非空 1,503、空 46；本份快照的 CDNDownloadPath、SceneLimited 和版本范围均为空。

**修正 Stage179 的临时标签：** Stage179 通用 wire parser 把 field 3 暂记为“语音事件组”；与 Stage135 schema 对照后，确认它实际是 CQuickChatDisplay。原始记录保留，本阶段按正确语义重新导出。

## CQuickChatDisplay 映射
field 1 SituationID；field 2 Items（Dialect Item ID 列表）；field 3 QuickChatIDs；field 4/5 为版本范围。127 条展示记录展开为 3,009 个 SituationID / DialectItemID / QuickChatID 候选关系，1,384 条 QuickChat 至少关联一个 display item 候选。这是配置层候选关系，不等于玩家最终选中的方言包。

## 两条音频路径必须区分
**UI/预览分支：** GameBase 的 s0a 按 xc 查记录；Q1a 用 SoundID 生成 Chat_N（空值回退 QuickChat ID），按本地偏好键选择 Man/Woman，再通过 G8a 映射到 `BundleGameCommon://sound/{Man|Woman}/...mp3`。G8a 提取 145 个预览基础 key（Man 74、Woman 71），按记录计命中 Man 1,222、Woman 1,219。

**真实局内播放分支（Stage134）：** ModuleInGameBase.PlayChatVoiceByChatID 先按玩家座位解析 DialectItemID，再 FindVoicePackByTalkID、ResolveSoundID，然后按需 DownloadDialect / PlayEffectWithItemID。ModuleBase 使用 CQuickChatDisplay.Items / QuickChatIDs 构造试听路径，并读取 isAudition、CDNDownloadPath。Stage134 已确认旧式 OGG ZIP 方言路径与 Mina/MP3 engine-cache 分支并存；播放前还会检查本地 loose path、FullPackages 和 Addressables。G8a 是 UI/预览基础路径，不是完整的局内播放流程。

设备缓存 MP3 位于 `res/Sound/{Man|Woman}/chat_N.mp3`，G8a URI 使用 `BundleGameCommon://...`；当前只确认编号关联线索，未提取 BundleGameCommon 二进制做 SHA-256 对比。chat_86/chat_88 的 display item 候选包括 32014156，但尚未用 ItemInfoCfg3D 验证最终选中项和 PackageFileName。

## 产物
完整 parser、CSV 清单、QuickChat 音频映射、display crosswalk、源码证据和详细报告已打包为 `DDZ_Stage180_WXAPKG_QuickChat_Mapping.zip`。

## 进度
| 子任务 | 进度 |
|---|---:|
| wxapkg 包头/索引/成员边界 | 100% |
| 主包与插件识别 | 100% |
| app-config / BundleDeps 分包图 | 80% |
| QuickChat schema 源码确认 | 100% |
| QuickChat → G8a 预览基础 URI | 100% |
| CQuickChatDisplay → DialectItem 候选 | 100% |
| 方言资源最终包/URL 与实际播放文件 | 45% |
| BundleGameCommon 二进制提取/哈希 | 20% |
| 186 个 AppBrand 包/索引补采 | 0% |

**总体进度仍为 96%**（工程范围加权估算，不是运行时等价率或交付完成率）。方言 ItemInfo、BundleGameCommon 音频二进制及 186 个 AppBrand 文件仍未闭环。

## Stage181
1. 定位 ItemInfoCfg3D / UIGameDecorationCfg3D 的 DialectItem 记录，验证 At、PackageFileName、DownloadUrl。
2. 定位 BundleGameCommon UnityFS Bundle，提取 Chat_N.mp3 并哈希。
3. 优先追踪 chat_86/chat_88 候选 32014156。
4. 执行 Stage179 定向补采：commLib 3、firstParty 67、pagesidx 116；不重采 general 或 legacy 194 个文件。
5. 还原 ModuleBaseDDZ、ModuleCardAlgorithm、ModuleInGameBase、ModuleOutGame 的调用图。
