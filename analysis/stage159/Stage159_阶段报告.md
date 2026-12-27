# Stage159 阶段报告：172 个方言包缓存归档优先级与本地批量整理脚本

## 本阶段完成

1. 按 extracted_audio_count、文件大小和当前仓库覆盖情况，为 172 个 dialect_package 任务建立优先级表。
2. 新增 PowerShell 脚本，读取 audio_download_report.json 中的本地 cached path，计算 MD5/SHA256 并复制现有 ZIP 到 staging 目录。
3. 脚本不会发起网络请求，也不会重新下载任何资源；缺失的本地文件只会标记为 missing。

## 优先级规则

- P1：extracted_audio_count ≥ 230，优先归档，资源覆盖较大。
- P2：extracted_audio_count ≥ 100。
- P3：extracted_audio_count < 100 或报告未给出数量。
- 已在仓库或语音.zip 内嵌的包仍保留来源标记，后续按 SHA256 去重。

## 新增文件

- DDZ_DialectPackage_Cache_Priority.csv：172 个方言包任务的优先级、URL host、大小、提取数量、本地缓存路径和仓库覆盖状态。
- Prepare_Cached_Dialect_Archives.ps1：Windows PowerShell 本地缓存批量复制与哈希脚本。
- Stage159_阶段报告.md。

## 进度估算

- 172 个方言包缓存归档计划：**100%**（任务清单与脚本已完成）。
- 172 个方言包实际哈希入库：**当前仅四个已上传 ZIP 完成**，其余等待本地脚本运行后的文件。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 在用户原始 Windows 缓存环境运行脚本，将本地 172 个 ZIP 复制到 staging 并生成 SHA256 清单。
2. 将 staging 中新增 ZIP 逐批上传至仓库或资料库，再合并到 Master Manifest。
3. 获取 QuickChatVoiceCfg.pbbin.mina 与 UIGameDecorationCfg3D.pbbin.app3d 原始配置。
4. 获取四个 split-chat Bundle 二进制并完成对象级映射。
5. 恢复 native launcher/WX Provider 的真实下载 URL。

## 下一阶段（Stage160）

继续检查已有 Catalog AudioPath 与 172 个 dialect_package 文件名的覆盖关系，优先识别下载任务中与当前 1,238 条 Catalog voice path 对应的包名和 Chat_N 覆盖，建立待上传包与路径的映射。
