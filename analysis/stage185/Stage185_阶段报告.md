# Stage185：AppBrand commLib / firstParty 插件包 root-stream 补采

## 目标
Stage184 已确认主程序依赖一个未匹配 app-config.gamePlugins 的运行时插件 MiniGameChat（unity-sdk/chat.js）。当前 51 个 wxapkg 未包含其实现，因此检查微信 AppBrand 的 commLib 与 firstParty 包缓存。

## 目标清单
从现有 Targeted_File_Inventory.csv 精确筛选：
- appbrand_commLib：3 个 .wxapkg
- appbrand_firstParty：67 个 .wxapkg
- 合计 70 个；本次上传 ZIP 中两个目录实际文件数均为 0。

Stage178 旧采集器对私有目录使用普通 adb pull，且没有逐文件检查退出码与文件大小。对 /data/data/com.tencent.mm 私有路径而言，这可能是采集失败点，但目前没有设备端日志证明具体原因，不能将其写成已证实结论。

## 新采集器
Collect_AppBrand_Plugin_Packages.ps1 + BAT 仅处理上述 70 个包。每个文件执行：
1. su -c stat -c %s 读取远端大小；
2. adb exec-out su -c cat 以 root 流式复制；
3. 检查 ADB 退出码；
4. 检查本地非空且大小匹配；
5. 计算 SHA-256；
6. 输出逐文件结果 CSV。

明确排除 appbrand/pkg/general（已归档为 ddz.zip）、pagesidx、legacy_wxanewfiles、聊天数据库、消息、联系人和个人媒体。

## 进度
| 子任务 | 进度 |
|---|---:|
| 70 个目标包路径确认 | 100% |
| root-stream 采集脚本 | 100% |
| 70 个 wxapkg 实际补采 | 0%（待设备执行） |
| MiniGameChat provider 定位 | 0%（待解析补采包） |

**总体工程进度仍为 96%**（工程范围加权估算，不是运行时等价率或交付完成率）。

## 执行
解压阶段 ZIP，双击 BAT，粘贴 Targeted_File_Inventory.csv 完整路径。完成后上传 Stage185_AppBrand_Plugin_Packages 文件夹。

## 下一阶段
解析 70 个 AppBrand 包，优先检索 MiniGameChat、WXChatCreate、WXChatSetSignature、provider AppID 与 plugin.json。若未找到，再利用 pagesidx 的 116 个索引文件做精确归属映射。
