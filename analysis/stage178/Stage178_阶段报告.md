# Stage178：微信小游戏包缓存与索引定向文件盘点

## Stage177 上传结果复核
- ZIP 共 12 个条目，只有 2 个实际文件：`existing_roots.txt` 与 `wechat_directory_inventory.csv`。
- 目录清单 17,486 行；按路径去重后确认有大量微信 AppBrand / 小程序缓存目录。
- SHA256 manifest 的 2/2 文件大小与哈希记录结构完整。
- 没有采集到任何实际 `.wxapkg`、`.bundle`、`.resource`、`.hash`、配置或音频文件；`files/*` 目录均为空。因此这次 ZIP 是目录清单，不是资源文件采集包。

## 重要发现
1. `/data/data/com.tencent.mm/MicroMsg/appbrand/pkg` 存在，下面有 `commLib`、`firstParty`、`general` 等目录。
2. `/data/data/com.tencent.mm/MicroMsg/appbrand/pagesidx` 存在。
3. `/data/data/com.tencent.mm/MicroMsg/appbrand/web_renderingcache` 下有约 492 个以 `wx` + 16 位十六进制 ID 命名的小游戏/小程序缓存目录。
4. `/data/data/com.tencent.mm/MicroMsg/CronetCache/appbrand`、`MicroMsg/weapp_core` 及 appbrand0–4 WebView profile 目录存在。
5. `/data/data/com.tencent.mm/MicroMsg/<account-hash>/game`、`appbrand`、`weapp_core` 等目录也存在，但本阶段不采集账号数据库、聊天消息、联系人、语音消息或个人媒体。

这些目录名证明微信 AppBrand 缓存体系存在，但不能单凭目录名断言其中包含目标斗地主小游戏。下一步需要文件名、文件大小、包索引和小游戏 AppID 交叉验证。

## 新增工具
- `Collect_DDZ_WeChat_Targeted_Files.ps1`：枚举上述 AppBrand / WebView / Cronet 缓存根中的文件路径；完整拉取 appbrand/pkg 和 pagesidx；只拉取其他目录中命中游戏/音频/配置扩展名或关键词的高置信候选。
- `Run_Collect_DDZ_WeChat_Targeted_Files.bat`：双击启动。
- 输出 `Targeted_File_Inventory.csv` 与 SHA256 manifest。
- 刻意排除消息数据库、语音消息、联系人和个人媒体。

## 进度
- Stage177 目录清单复核：100%
- 微信 AppBrand 缓存结构定位：100%（仅目录级）
- 文件级索引与候选资源采集：0%（待手机运行）
- 小游戏 AppID 与斗地主归属识别：0%
- 总体工程范围加权估算：96%（不是运行时等价率或最终交付完成率）

## 未完成事项
1. 运行 Stage178 脚本并上传 `Device_Cache_Targeted_Collection`。
2. 通过 pagesidx / pkg / web_renderingcache 元数据定位目标小游戏 AppID。
3. 根据 AppID 对应缓存目录提取小游戏包与资源清单。
4. 定位 QuickChatVoiceCfg、Dialect 配置和 split-chat Bundle。
5. 将候选资源与既有 Catalog、BundleDeps、ExternalFiles 映射交叉验证。

## 下一阶段
Stage179：解析 AppBrand 包索引、小游戏 AppID 和缓存文件格式，按证据确认斗地主小游戏包归属。


## 用户补充确认（2026-12-27）
用户明确确认：手机路径 `/data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general` 保存的就是资料库中的原始 `ddz.zip` 压缩包。因此该目录应视为已确认的斗地主原始包采集位置，而不是普通未知 AppBrand 缓存目录。

已回查资料库原始文件 `/DDZ_深度还原项目/00_原始资料/ddz.zip`：
- 文件大小：10,315,893 bytes。
- ZIP 内含 `general/` 目录及 51 个 `.wxapkg` 文件。
- 当前阶段仅确认归档结构与文件数量；51 个包中各自的小游戏 AppID、包版本、目标斗地主主包/分包关系仍需逐包解析确认。

Stage178 采集脚本已将 `/data/data/com.tencent.mm/MicroMsg/appbrand/pkg` 设为完整采集目录（`pull=$true`），因此会拉取其中 general 下的原始包文件；无需再把 general 当作待猜测的目录。
