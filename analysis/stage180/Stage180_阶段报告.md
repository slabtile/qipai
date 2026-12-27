# Stage180：wxapkg 主包/分包识别与 QuickChat 音频源码映射

## 输入
复用资料库已归档的 `ddz.zip`（51 个 wxapkg）与 Stage179 设备采集包中的 QuickChatVoiceCfg / MP3；不重新采集设备，不触碰聊天数据库、联系人或个人媒体。

## wxapkg 解析
实证包格式：`0xBE` magic、offset 1 的 info、offset 5 的 big-endian index_length、offset 9 的 data_length、offset 13 的 `0xED` 标记、offset 14 的 member count，随后为 name length / UTF-8 path / absolute offset / size。index_end = 14 + index_length。所有成员偏移均位于数据区且不越过包尾，data_length 与实际数据区长度相符。

- 51/51 个包解析成功，0 个错误，共 147 个成员。
- 主包：`_468376753_481.wxapkg`，90 个成员，包含 app-config.json、game.js、assets/BundleDeps.json。
- app-config 声明 138 个 subPackages，当前 ZIP 中有 45 个匹配的分包 game.js。
- BundleDeps 有 629 个 bundle 项、62 个 module dependency 名称；当前下载模块中直接匹配 6 项：ModuleInGameBase、ModuleCPGame、ModuleBase、ModuleBaseDDZ、ModuleOutGame、ModuleActivityIconBase。
- 4/4 插件包与 app-config.gamePlugins provider 精确匹配：qq-wxa-plugin 1.0.8、UnityPlugin 1.2.79、MiniGamePCHighPerformance 0.0.27、MiniGameCommon latest。
- 重点包：ModuleBaseDDZ `_-540842315_481.wxapkg`；ModuleCardAlgorithm `_-1081621921_481.wxapkg`；ModuleCardAlgorithmBase `_1481313678_481.wxapkg`；ModuleInGameBase `_-1565087784_481.wxapkg`；ModuleOutGame `_1212887198_481.wxapkg`；GameBase `_1252569603_481.wxapkg`；OutGameUI `_466078532_481.wxapkg`。

## QuickChat schema 与真实音频映射
从 OutGameUI/game.js 的 Protobuf decoder 确认顶层字段：
- field 1 c6e：聊天分类。
- field 2 j7b：QuickChat 条目，字段 xc=聊天 ID、Text=文本、Q_d=替代文本、Qgd=音频编号字符串、gwd=布尔标记、Zib=分类、wa/nU=重复嵌套字段、pZd/iTd=可选字符串。
- field 3 uTd：方言映射组，a_d 为组值、GAc 为候选 dialect item ID 列表、iK 为 chat ID 列表。
- field 4–7 为其他配置结构，仍保留在导出数据中。

GameBase/game.js 的行为已确认：
1. s0a 按 xc 查找 QuickChat 记录。
2. Q1a 生成 `Chat_${parseInt(Qgd,10)}`；Qgd 为空时回退到 `Chat_${xc}`。
3. 按本地偏好键 5001/50010105 选择 Man 或 Woman。
4. g.U1a / g.F8a 优先尝试当前方言包；否则回退到 g.G8a 的基础 URI。
5. g.G8a 的基础路径为 `BundleGameCommon://sound/{Man|Woman}/...mp3`。
6. uTd 的 iK 关联 chat ID，GAc 提供候选 dialect item ID；Q1a 会检查候选配置的 At===49，再使用 PackageFileName / DownloadUrl，并在 engine-cache/{PackageFileName}/{Man|Woman}/Chat_N.mp3 查找或下载。
7. g.t0a 会筛选 gwd===true 的 QuickChat。

数据统计：1,549 条 QuickChat，gwd=true 1,494、false 55；127 个方言组，展开为 3,009 个 chatID→dialectItemID 候选对，1,384 条 QuickChat 至少有一个候选。G8a 提取 145 个基础音频 key（Man 74、Woman 71）；按记录计基础 URI 命中 Man 1,222、Woman 1,219。未命中 G8a 不等于没有音频，可能走方言分支。

关键样本：
| ID | 文本 | 音频 key | Man 基础 URI | Woman 基础 URI | 方言候选 |
|---:|---|---|---|---|---|
| 0 | 大家好，很高兴见到各位 | Chat_0 | 有 | 有 | 无 |
| 21 | 十七张牌，你能秒我？！ | Chat_21 | 有 | 有 | 32014000、32014063 |
| 81 | 欢乐&%……#@哈基米 | Chat_81 | 有 | 无 | 无 |
| 82 | 我要验牌 | Chat_82 | 有 | 无 | 多个 |
| 86 | 一定不要急~ | Chat_86 | 无 | 无 | 32014156 |
| 88 | 你的胆子真是肥嘟嘟的 | Chat_88 | 无 | 无 | 32014156 |

## 设备缓存 MP3 对照限制
设备缓存文件位于 `res/Sound/{Man|Woman}/chat_N.mp3`，源码基础 URI 位于 `BundleGameCommon://sound/{Man|Woman}/{Gender}_Chat_N.mp3`。编号可以关联，但路径体系不同；目前没有提取 BundleGameCommon 对应 MP3 并做 SHA-256 比较，不能宣称二者二进制相同。缓存中 chat_81 只有 Woman；chat_82/86/88 男女都有。源码基础 URI 对 chat_81/82 只有 Man 路径，chat_86/88 则依赖进一步验证方言分支。

## 产物
完整 CSV、解析器和详细阶段报告见本阶段 ZIP：`DDZ_Stage180_WXAPKG_QuickChat_Mapping.zip`。包含 wxapkg inventory/member manifest、module/subpackage/plugin map、BundleDeps catalog、QuickChat audio map、dialect groups/candidates、G8a key map、机器摘要和源码证据。

## 进度
| 子任务 | 进度 |
|---|---:|
| 51 个 wxapkg 包头/索引/成员边界 | 100% |
| 主包与插件识别 | 100% |
| app-config / BundleDeps 分包图 | 80% |
| QuickChat Protobuf schema 源码确认 | 100% |
| QuickChat → 基础音频 URI 映射 | 100% |
| 方言资源最终包/URL 映射 | 45% |
| BundleGameCommon 音频二进制提取/哈希闭环 | 20% |
| 186 个 AppBrand 包/索引补采 | 0% |

**总体进度仍为 96%**（工程范围加权估算，不是运行时等价率或交付完成率）。本阶段闭合了 QuickChat ID → Qgd → Chat_N → 基础 URI，但方言包和 BundleGameCommon 二进制未闭环，186 个 AppBrand 文件也尚未补采。

## 未完成与下一阶段
1. 定位 dialect ItemInfo 配置，验证 At===49，解析 PackageFileName / DownloadUrl。
2. 定位 BundleGameCommon 对应 UnityFS Bundle，提取 Man/Woman Chat_N.mp3 并哈希对比。
3. 优先追踪 chat_86/chat_88 的 dialect item 32014156。
4. 执行 Stage179 定向补采：commLib 3、firstParty 67、pagesidx 116；不重采 general 或 legacy 194 个文件。
5. 继续还原 ModuleBaseDDZ、ModuleCardAlgorithm、ModuleCardAlgorithmBase、ModuleInGameBase、ModuleOutGame。
