# Stage160 阶段报告：172 个方言包与 Catalog VoicePath 文件夹覆盖交叉

## 本阶段完成

将 audio_download_report.json 中的 172 个 dialect_package URL 文件名映射为候选资源目录名，与 Stage131 的 1,238 条 Catalog VoicePath 路径按目录名精确交叉。

## 覆盖统计

- 方言包任务：172。
- 精确命中 Catalog VoicePath 文件夹：2。
- 存在 Chat_N.ogg 路径的包：2。
- 精确命中的 Catalog voice path：28。
- 精确命中的 Chat_N OGG 路径：28。
- 无精确文件夹命中的包：170。

## 解释边界

- 本阶段只用 ZIP 文件名推导目录名，并与 Catalog 路径做精确目录匹配；不能证明本地缓存 ZIP 的内容与 Catalog 资源完全相同。
- 有些包名包含版本后缀或别名，可能存在目录名不一致；无精确命中不等于资源一定不存在。
- Chat_N OGG 路径仅表示 Catalog 中存在该包目录下的文件路径，真正的运行时 SoundID/ItemID 仍需 QuickChatVoiceCfg 与 UIGameDecorationCfg3D 原始 pbbin。

## 新增文件

- DDZ_DialectPackage_CatalogVoicePath_Coverage.csv：172 个包的目录名、voice path 数量、Chat_N 数量和 ID 样本。
- DDZ_DialectPackage_CatalogVoicePath_Summary.csv：精确目录覆盖统计。
- Stage160_阶段报告.md。

## 进度估算

- 方言包 URL/目录名与 Catalog VoicePath 覆盖交叉子任务：**100%**（精确名称匹配部分）。
- 方言包内容哈希入库子任务：**当前四包完成，其他包待用户本地归档**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 对无精确目录命中的包名建立别名/版本号归一化映射。
2. 将其余缓存 ZIP 复制到 staging 并逐包计算 SHA256，纳入 Master Manifest。
3. 获取 QuickChatVoiceCfg.pbbin.mina 与 UIGameDecorationCfg3D.pbbin.app3d。
4. 获取四个 split-chat Bundle 二进制并完成 Container/AudioClip 映射。
5. 恢复 native WX Provider/launcher 的真实 URL 解析。

## 下一阶段（Stage161）

继续分析无精确匹配的包名，利用 Catalog 中已知 Dialect_Package 目录、下载 URL 文件名和 Stage131 目录前缀进行别名/版本归一化；同时对高优先级 P1 包建立优先上传列表。
