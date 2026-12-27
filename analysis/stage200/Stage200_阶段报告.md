# Stage200：AppBrand 包清单核验与 provider 静态证据扫描

## 基线与仓库状态

- GitHub 仓库：`slabtile/qipai`，分支 `main`。
- 阶段起点经完整递归 Git Tree 核验为 Stage199；本阶段已在仓库新增 Stage200，当前最新阶段目录为 Stage200。
- 本阶段沿用 Stage199，不改写既有完整阶段归档。
- Stage196 已确认仓库根目录 `commLib.zip` 对应微信 AppBrand 公共运行时包 `_1123949441_1697.wxapkg`，内部版本 3.18.3；它不是斗地主业务插件包，也没有直接包含 MiniGameChat 插件本体。
- Stage179 / Stage185 精确目标为 3 个 commLib 包与 67 个 firstParty 包。现有仓库仅能由报告确认其中已取得 1697；缺失的两个包名为 `_1123949441_1688.wxapkg`、`_1123949441_1694.wxapkg`。67 个 firstParty 的逐文件路径没有随当前仓库归档，不能在本阶段臆造名称。
- 当前仓库未找到 `Targeted_File_Inventory.csv`、`Stage179_AppBrand_Pull_Result.csv` 或 70 个目标包的 root-stream 补采结果。

## Stage199 已经确认的结论（继续作为证据边界）

1. 游戏侧调用 `requirePlugin('MiniGameChat')`，并通过 `WXChat*` 适配层连接 Unity。
2. 微信运行时按 alias 读取 `WXConfig.plugins || WXConfig.gamePlugins`，将配置项中的 `provider` 转成 `__plugin__/{provider}/...` 入口。
3. Service / WAGame 再按 provider ID 初始化 `call_plugin_info` 元数据、验证状态与域名；`separatedPlugins` 也是 provider ID 层级，不是 alias 表。
4. 目前没有实际运行时 `WXConfig.plugins`、`appContactInfo.call_plugin_info`、`separatedPlugins` 值，也没有 `MiniGameChat` 的 provider ID、plugin.json 或 plugin.js。
5. 因此，不能把“alias 的静态调用和宿主加载器已还原”写成“插件已成功注册/加载”。

## 本阶段新增工具

`tools/wxapkg/audit_appbrand_provider_stage200.py`：

- 输入用户提供的 commLib / firstParty 包目录，支持散装 `.wxapkg` 及外层 ZIP 内的 `.wxapkg`。
- 复用现有 WXAPKG 解析器，校验包头、索引长度、数据长度、成员路径安全性、成员边界及重叠。
- 输出包级 SHA-256、成员级 SHA-256、成员索引、重复哈希交叉表。
- 针对 `MiniGameChat`、`WXChatCreate`、`WXChatSetSignature`、`WXSDKManagerHandler`、`requirePlugin`、`call_plugin_info`、`separatedPlugins`、`plugin_id` 等字面量提取上下文。
- 对 `plugin.json`、`app.json`、`game.json`、`package.json` 做 JSON 解析，只有当 alias key 对应对象中实际存在 `provider` 字段时才输出 alias→provider 候选映射。
- 可选接收精确目标 Inventory，生成逐文件 reconciliation 表。
- 不访问聊天数据库、联系人、个人媒体、`appbrand/pkg/general`，不把静态证据冒充设备运行时结果。

## 本阶段核验结果

Stage200 已完成仓库基线复核、缺失输入边界确认、定向扫描器和机器可读覆盖交叉表提交。由于当前仓库没有 70 个目标包或逐文件采集结果，本轮不能对不存在的文件执行解析，也不能宣称已经找到 MiniGameChat provider。扫描器尚未对 69 个目标包体执行批量验证；实际扫描结果必须以补采包体运行结果为准。

| 项目 | 当前状态 |
|---|---|
| 最新阶段 | Stage200，已提交并由完整 Git Tree 复核 |
| commLib 1697 | 已取得并在 Stage196 静态解析 |
| commLib 1688 / 1694 | 未取得 |
| firstParty 67 个包 | 未取得逐文件包体 |
| MiniGameChat provider ID | 未闭环 |
| 设备运行时 WXConfig / verifyPlugin 数据 | 未取得 |
| Stage200 定向解析工具 | 已新增，待目标包体输入后运行 |

## 当前总体进度

**96%**（工程范围加权估算；不是运行时等价率、源码原貌还原率或最终交付完成率）。本阶段增加了包体核验与 provider 证据提取工具，但没有新增目标包体证据，因此不提高总体估算。

## 未完成事项

1. 从设备运行 Stage179 root-stream 补采脚本，提交 3 个 commLib 与 67 个 firstParty 的逐文件结果；保留失败行和远端大小/本地大小信息。
2. 将 Inventory CSV 一并归档到仓库，避免后续阶段无法核对 67 个 firstParty 的精确来源路径。
3. 对取得的 69 个目标包运行本阶段扫描器，先按包 SHA-256 去重，再分析 plugin.json、app.json、provider、alias、plugin.js。
4. 对 116 个 pagesidx 索引只做定向关联分析，不与 69 个 WXAPKG 混为一谈。
5. 若静态包仍不包含 live config，下一步需要设备端定向采集实际小游戏运行时配置/插件加载日志；仅靠 commLib runtime 源代码无法恢复后端响应值。

## 执行方式

```powershell
python tools/wxapkg/audit_appbrand_provider_stage200.py "<AppBrand包目录>" --output-dir "<Stage200输出目录>" --inventory "<Targeted_File_Inventory.csv>"
```

不提供 `--inventory` 时，扫描器仍会解析包体，但不会生成目标路径匹配结果。
