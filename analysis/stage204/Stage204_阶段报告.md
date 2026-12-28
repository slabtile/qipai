# Stage204：GameDecorationNewCfg_H5 配置 810 动态加载协议与精准采集

## 本阶段结论

Stage203 已证明 32014156「语音包·英雄卡白泽」在 ItemInfoCfg3D Mina 表中存在，但当前 UIGameDecorationCfg3D 旧式 OGG 扩展表中没有该 ID。继续追踪 GameBase 后确认：32014156 所需的 PackageFileName / DownloadUrl / EffectFiles 应优先从配置 ID 810 的 GameDecorationNewCfg_H5.json 动态表恢复，而不是继续在 PBBIN 文件目录里搜索。

配置 810 由游戏服务器 AppDir 通道加载，运行时解析为 JSON 后进入内存的 Gc.rHa。客户端还会把配置响应正文缓存为 cfg_810.cfg，MD5 索引缓存为 cfg_md5.cfg。

## 1. 配置 810 加载生命周期

### 1.1 注册
GameBase src/GameBase/game.js（_1252569603_481，源码偏移 497209）注册：
- Config ID：810
- 名称：GameDecorationNewCfg_H5.json
- wL=0：走 JSON 解析路径
- kK="all"：全量配置类型

### 1.2 启动预载
Common src/Common/game.js（_400978107_481，偏移 1412497）定义 FYb()，通过 $k([ItemInfo_H5 ID, GameDecorationNewCfg_H5 ID]) 同时加载两份配置；完成后建立 /Sound 和 /engine-cache/Sound 目录。进入游戏的 HLFlow_enterGame 在 MZa 前调用 FYb()（偏移约 350978）。因此该表在正常进入玩法流程时自动请求，不需要等待用户打开特殊方言商店页面。

### 1.3 为什么设备 ZIP 中没有该 JSON
GameBase g.Zk(id)（偏移 49334）仅对 bJ / Vda 两个特定 ID 调用 g.Mj(vL) 从本地 JSON 文件加载。其它 ID，包括 810，走 g.M.Z.eQd(810,false,callback)。因此之前在 cfg_mina/cfgs 或设备缓存 ZIP 中找不到 JSON，并不说明运行时没有这张表；配置由通用游戏服务器通道下发。

## 2. 游戏服务器协议路径

GameBase g.Th.prototype.eQd（偏移 456185）调用顺序：
1. LHa(id, force) 读取配置 MD5 缓存；
2. bna(id, md5) 发起 AppDir 查询；
3. bna 通过 g.se(Zg,10401,104,request,responseParser,callback) 发送游戏服务器消息 10401 / 子协议 104；
4. 回调返回 x.Shi，eQd 读取其中字段并取出配置正文。

bna 位于公共 GameServer 代码 _468376753_481/game.js 偏移 484993。请求中包含 StuffID、客户端版本/类型、MD5 和玩家会话标识。响应消费位置可确定：
- q.Flg.Elg.V：响应所指配置 ID；
- q.Flg.UYh.V：配置 MD5；
- q.ORf：配置文本正文；
- q.RDj.V：客户端缓存更新/使用缓存分支标志。

这里确认的是静态调用和字段读取关系，尚未抓到该游戏会话实际返回的 810 响应正文，因此不能填造白泽包名或 URL。

## 3. 客户端缓存路径

GameBase 偏移约 6060：
- FHa(id) 生成 /cfg_<id>.cfg；如果 /TsdkTransformCache 目录存在，则使用 /TsdkTransformCache/cfg_<id>.cfg。
- HHa(id,body) 将服务器返回配置正文写入该文件。
- IHa() 选择 /TsdkTransformHashCache/cfg_md5.cfg（如目录存在）或根路径 cfg_md5.cfg。
- JHa() 将 gcb 中的配置 MD5 索引序列化到该文件。

Common 文件系统适配层（_468376753_481/game.js，偏移约 396470–400900）证明 Nba=wx.getFileSystemManager()、Qba=wx.env.USER_DATA_PATH，g.Sb() 将 /xxx 虚拟路径映射到 wx.env.USER_DATA_PATH + /xxx。物理候选路径：
- 配置正文：USER_DATA_PATH/TsdkTransformCache/cfg_810.cfg；若目录不存在则 USER_DATA_PATH/cfg_810.cfg；
- MD5 索引：USER_DATA_PATH/TsdkTransformHashCache/cfg_md5.cfg；若目录不存在则 USER_DATA_PATH/cfg_md5.cfg。

更直接的办法是在 g.Zk 的 eQd 回调中、JSON parse 前，将 810 原始字符串写到 wx.env.USER_DATA_PATH 根目录。

## 4. 配置 810 如何变成方言包记录

GameBase Uk（偏移约 76775）对 ID 810 执行 UOa(f)。UOa / initDecorationCfg（偏移约 69843）：
- 初始化 Gc.rHa；
- 遍历动态配置各分组；
- 按版本字段过滤；
- 只保留带 ItemID 或 DecorationItemID 的记录。

随后 g.Sm（偏移约 73877）遍历该表并匹配 ItemID / DecorationItemID，返回整条动态记录。

白泽资源管理分支（GameBase 偏移约 266704–267250）直接读取：
- PackageFileName
- EffectFiles（缺省回退为 115）
- DownloadUrl

当 engine-cache/<PackageFileName> 不存在或音频文件数不足时，客户端按 DownloadUrl 下载并解压到 wx.env.USER_DATA_PATH/engine-cache/。这是 32014156 下一条精确资源闭环。

## 5. 可复现采集补丁

新增：
- tools/wxapkg/capture_stage204_game_decoration_h5.py
- tools/wxapkg/analyze_stage204_config810_capture.py

采集脚本不覆盖输入源文件，生成 patched GameBase/game.js。它在 g.Zk 的 g.M.Z.eQd 回调中加入只针对 ID 810 的导出钩子，并在原有 JSON parse 前写出：
- wx.env.USER_DATA_PATH/GameDecorationNewCfg_H5_810.json
- wx.env.USER_DATA_PATH/GameDecorationNewCfg_H5_810.capture.json

捕获失败只记录日志，不改变原回调结果。脚本检查插入点恰好出现一次，防止错改其他版本源码。

命令：
python capture_stage204_game_decoration_h5.py --source unpacked/_1252569603_481/src/GameBase/game.js --output patched/GameBase/game.js

将输出文件替换到测试用 WXAPKG 的对应 GameBase 模块后，正常进入游戏一次。采集结束后从微信小游戏用户数据目录导出上述 JSON。原始 ddz.zip 和仓库源包不应覆盖；始终在副本中测试。

## 6. 下一步
1. 取得实际响应 JSON，查找 ItemID / DecorationItemID 32014156，并保存完整原始记录。
2. 恢复 PackageFileName、DownloadUrl、EffectFiles、PreviewVoice 等字段。
3. 按 DownloadUrl / PackageFileName 定位或下载专属 ZIP，验证 CRC / SHA256 并列出目录。
4. 验证 Man/Chat_0.mp3 至 Man/Chat_10.mp3 与 QuickChat 21001–21011 / SoundID 0–10 的内容关系，不能仅凭命名确认。
5. 继续补齐四个 split-chat Bundle 和 BundleGameCommon 音频二进制。

## 7. 总体进度
96%（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。本阶段精确定位数据源、请求通道、响应字段、内存表和客户端缓存路径，并产出采集补丁；但没有实际服务器响应数据，尚不能恢复白泽专属语音包元数据或音频负载。
