# Stage158 阶段报告：194 条下载任务与 GitHub 归档覆盖清点

## 本阶段完成

将 audio_download_report.json 的 194 条任务逐条展开，与 GitHub 仓库当前 ZIP 文件及语音.zip 的两个内嵌包做 basename 级覆盖核对。

## 下载任务统计

- 总任务：194。
- dialect_package：172。
- direct_audio_file：22。
- 已缓存：194。
- 下载失败：0。
- 任务中提取音频总数：19977。
- 当前仓库 ZIP 文件：6 个。
- 可在仓库中找到独立 ZIP 或语音.zip 内嵌 ZIP 的 dialect_package：6/172。

## HumanMale/HumanFemale 任务

- HumanFemale_Dialect_Package.zip：status=cached，bytes=741881，extracted_audio_count=14，归档来源=语音.zip
- HumanMale_Dialect_Package.zip：status=cached，bytes=724441，extracted_audio_count=14，归档来源=语音.zip

## 归档缺口

- 当前 GitHub 仓库只包含少量原始 ZIP；其余缓存资源仍只在下载报告所记录的用户本地缓存目录中。
- 不能因为 report 状态为 cached 就声称对应 ZIP 已上传到 GitHub；cached 表示原下载器缓存可用，不代表仓库当前包含该二进制。
- 本阶段只清点，不重新下载任何已缓存任务。

## 新增文件

- DDZ_AudioDownload_Task_Master.csv：194 条任务完整 URL、host、缓存状态、本地缓存路径和仓库覆盖情况。
- DDZ_DialectPackage_Repository_Gap.csv：172 个方言包任务的逐项归档缺口表。
- Stage158_阶段报告.md。

## 进度估算

- 194 条下载任务与仓库归档覆盖清点：**100%**。
- 172 个方言包内容哈希纳入 Master Manifest：**当前四包完成，其余待取得二进制**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 从用户本地缓存目录批量上传其余已缓存 dialect_package ZIP，避免重新下载。
2. 对新增 ZIP 执行 CRC32/SHA256 并合并到 Stage157 Master Manifest。
3. 获取 QuickChatVoiceCfg.pbbin.mina 和 UIGameDecorationCfg3D.pbbin.app3d 原始配置。
4. 获取四个 split-chat Bundle 二进制并完成 AssetBundle Container/AudioClip 解析。
5. 恢复 native launcher/WX Provider 的真实下载 URL。

## 下一阶段（Stage159）

继续按 report 的 cached_local_path 和 extracted_audio_count 对 172 个 dialect_package 分组，识别未入库的高价值方言包及 Chat_N 覆盖；优先建立批量归档/上传顺序，不重复下载已缓存资源。
