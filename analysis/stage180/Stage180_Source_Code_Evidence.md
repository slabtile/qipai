# Stage180 源码证据

- `OutGameUI/game.js` 中 QuickChatVoiceCfg 的生成式 Protobuf decoder：field 2 -> j7b；xc / Text / Q_d / Qgd / gwd / Zib / wa / nU / pZd / iTd；field 3 -> uTd；a_d / GAc / iK / wa / nU。
- `GameBase/game.js` 的 `s0a` 以 xc 查 QuickChat；`Q1a` 构造 Chat_N key，Qgd 为空回退 xc。
- `Q1a` 从本地偏好键选择 Man/Woman；`g.U1a` -> `g.F8a` 先尝试方言包，失败后回退 `g.G8a`。
- `g.G8a` 将 Chat_N 映射为 `BundleGameCommon://sound/{Man|Woman}/...`。
- `uTd.iK` 是 chat ID 列表，`uTd.GAc` 是 dialect item ID 候选列表；`Q1a` 只选择 ItemInfo 配置中 At===49 的候选。
- 方言播放读取 PackageFileName / DownloadUrl，目标缓存路径为 engine-cache/{PackageFileName}/{Man|Woman}/Chat_N.mp3。
- `g.t0a` 过滤 gwd===true。
- 以上为静态源码证据，未声称所有方言 CDN 音频均已下载或运行时行为已执行验证。
