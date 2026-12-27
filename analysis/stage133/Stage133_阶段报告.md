# Stage133 阶段报告：WXAPKG 内部文件表与语音运行时代码定位

## 本阶段工作

对 `ddz.zip` 中 51 个 WXAPKG 条目逐一解压 ZIP DEFLATE 数据流，按 WXAPKG 明文头部（0xBE / 0xED）解析成员表，并用 ZIP 中央目录 CRC32 校验每个解压后的 WXAPKG 载荷。随后按 WXAPKG 成员偏移与长度提取成员字节，生成内部文件清单，并扫描 JS/JSON/TXT/HTML/XML 中的 QuickChat、ChatVoice、Dialect_Package、Addressables、AudioClip、CDN 与下载相关标识。

## 解析结果

- WXAPKG 数量：51。
- WXAPKG 解压与 CRC32 校验通过：51/51。
- WXAPKG 内部成员：147 条。
- 关键字命中索引：328 条（同一术语每个文件最多保留前 4 个上下文窗口）。
- 所有包头标记均为 0xBE / 0xED；索引表长度均与实际解析的成员表字节数相符。

## 与斗地主语音相关的优先源码

| 成员路径 | 大小 | 重要命中 |
|---|---:|---|
| `/src/Unity/Framework/game.js` | 461694 | AudioClip, Addressables, download |
| `/src/Unity/ModuleInGameBase/game.js` | 4340927 | QuickChat, ChatVoice, download, Chat_ |
| `/UnityBundleInfo.js` | 623045 | Chat_ |
| `/src/Unity/ModuleBase/game.js` | 4087480 | QuickChatVoiceCfg, QuickChat, ChatVoice, Dialect_Package, VoiceCfg, Addressables, cdn, download, Chat_ |
| `/src/Unity/ModuleBaseDDZ/game.js` | 874280 | QuickChatVoiceCfg, QuickChat, ChatVoice, VoiceCfg, cdn, download |
| `/src/InGameUI/game.js` | 284348 | BundleCommon://, Chat_ |
| `/src/Unity/ModuleOutGame/game.js` | 3281284 | QuickChatVoiceCfg, QuickChat, ChatVoice, Dialect_Package, VoiceCfg, Addressables, cdn, download, Chat_ |
| `/src/BundledConfig/game.js` | 530736 | download, Chat_ |
| `/src/GameBase/game.js` | 1066445 | QuickChatVoiceCfg, QuickChat, ChatVoice, VoiceCfg, BundleCommon://, cdn, download, Chat_ |
| `/src/Unity/ModuleGameUpdateMina/game.js` | 3409 | download |
| `/src/OutGameUI/game.js` | 796594 | QuickChatVoiceCfg, QuickChat, ChatVoice, VoiceCfg, BundleCommon://, download, Chat_ |
| `/src/MainCocos/game.js` | 1258644 | AudioClip, download |

## 初步发现

- `/src/Unity/ModuleInGameBase/game.js` 中出现 QuickChat、ChatVoice 和大量 voice/download 相关逻辑。
- `/src/Unity/ModuleBase/game.js` 与 `/src/Unity/ModuleBaseDDZ/game.js` 均出现 QuickChatVoiceCfg / ChatVoice / VoiceCfg / Dialect_Package 等字符串。
- `/src/Unity/ModuleOutGame/game.js` 包含大量 QuickChatVoiceCfg、ChatVoice、VoiceCfg、CDN 与下载字符串。
- `/src/GameBase/game.js`、`/src/OutGameUI/game.js` 也包含聊天语音配置相关引用。
- `/src/Unity/Framework/game.js` 包含 Addressables、AudioClip 与资源下载逻辑。
- `/UnityBundleInfo.js` 是一个独立成员，后续应优先解析其内容以建立模块/Bundle 与文件名关系。

## 证据边界

本阶段已经解析 WXAPKG 的成员目录和源码文本中的字符串上下文，但尚未把混淆/压缩后的 JS 语义完整还原；关键字出现不等于完整运行时调用链。Catalog 的 split-chat Bundle 与 WXAPKG 中的 BundleCommon/Addressables 字符串之间尚未建立确定映射。需要继续提取配置对象、函数上下文和资源下载参数，尤其是 QuickChatVoiceCfg 的实际结构及 Chat ID 到音频路径的绑定。

## 进度估算

- WXAPKG 目录解析与语音运行时代码定位子任务：**55%**。
- 项目总体工程范围加权估算：**85%**（不是运行时等价率，也不是交付完成率）。

## 未完成事项

1. 精确定位 QuickChatVoiceCfg 对象定义与调用函数，恢复字段结构和 Chat ID 映射。
2. 解析 UnityBundleInfo.js、BundleDeps 与 framework/game.js，找出 split-chat Bundle 的下载地址和资源 URL 拼接规则。
3. 将 BundleCommon:// 与 Catalog Bundle 名、Addressables key 及运行时下载参数关联。
4. 解析 `语音.zip` 内嵌 HumanMale/HumanFemale ZIP，并对比其 14 个文件与既有下载产物。
5. 继续从 WXAPKG 资源配置中找出完整音频 Bundle 下载源。

## 下一阶段（Stage134）

优先围绕 QuickChatVoiceCfg 与 ChatVoice 搜索命中点恢复数据结构，提取 ID、语音包目录、相对路径、语言/性别字段；并解析 UnityBundleInfo.js 和资源更新模块，建立 Catalog Bundle 名到运行时 CDN URL 的证据链。
