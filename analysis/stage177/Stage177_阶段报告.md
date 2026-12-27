# Stage177：微信私有目录深度采集范围扩展

## 本阶段工作
- 核对 Stage171 原脚本：此前只扫描 `/storage/emulated/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles`，并只额外拉取固定的 18 个已知 Bundle。
- 新增 Root 深度采集脚本，扫描以下微信相关目录（目录不存在会跳过）：
  - `/data/data/com.tencent.mm`
  - `/data/user/0/com.tencent.mm`
  - `/data/user_de/0/com.tencent.mm`
  - `/data/media/0/Android/data/com.tencent.mm`
  - `/storage/emulated/0/Android/data/com.tencent.mm`
  - `/sdcard/Android/data/com.tencent.mm`
  - `/sdcard/tencent/MicroMsg`
  - `/storage/emulated/0/tencent/MicroMsg`
- 采集类型：`.bundle`、`.resource`、`.hash`、QuickChat/Voice/Dialect 配置、`.wxapkg`、压缩包及常见音频文件。
- 输出目录清单、每类远程路径清单和本地 SHA256 manifest；通过 `su -c id` 验证 Root。
- 不覆盖本地已存在的同路径目标文件；远程路径映射到文件名时用双下划线替代斜杠，降低同名覆盖风险。

## 重要限制
- 本阶段只完成采集工具扩展，尚未在用户手机上执行，不能声称已取得新设备数据。
- 微信私有目录包含账号数据库、缓存、用户文件等敏感数据。脚本仅面向用户自己的设备；上传前应检查采集目录，避免上传与项目无关的个人数据。
- `.wxapkg` 和归档可能较大；采集量取决于设备缓存状态。
- 文件扩展名只是筛选条件；是否属于斗地主小游戏、是否含语音资源，必须后续解析包内目录、文件头、哈希及资源引用才能确认。

## 进度
- 采集路径范围扩展：100%（脚本实现）
- 文件类型覆盖：100%（脚本实现）
- 手机端实际采集验证：0%（等待用户运行）
- 微信小程序包内容解析：0%（等待采集结果）
- 总体工程范围加权估算：96%（非运行时等价率或最终交付完成率）

## 未完成事项
1. 用户运行脚本并回传 `Device_Cache_Deep_Collection`。
2. 从目录清单识别具体斗地主小游戏目录和包标识。
3. 解包/解析命中的 `.wxapkg`，提取小游戏 JS、配置、资源索引。
4. 追踪 QuickChatVoiceCfg、Dialect 配置与语音 Bundle 的真实映射。
5. 将新增 Bundle 与 Stage176 的 96 个唯一 ExternalFiles CAB 路径及 Catalog/BundleDeps 交叉匹配。
6. 控制采集体积并排除微信个人数据。

## 下一阶段
Stage178：对新采集结果做文件类型识别、微信小游戏包归属判断、SHA256 去重和资源候选分级。
