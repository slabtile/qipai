# Stage206–221 GitHub 仓库资源缺口核查

核查时间：2026-12-28。仓库：slabtile/qipai，分支 main。

## 核查结果

当前 main 的 tree SHA 在 Stage211 提交后为 254ee0ffefb0d6884b203ac7ef1048893c9f84c7，共 671 个 tree entries。已有 analysis/stage201 至 stage205，以及仅部分提交的 analysis/stage211。没有发现 Stage206–210、Stage212–221 的阶段目录或文件。

这就是中间阶段资源没有出现在 GitHub 的原因：此前创建了阶段 ZIP/文件下载产物，但没有逐项执行 GitHub 文件提交。生成本地 ZIP、工具上传附件或出现在资料库，都不等于已经在 GitHub 建立文件。

## 本次采取的修复方式

- 逐一检查 Stage206–221 的 16 个 ZIP，ZIP CRC 均通过。
- 生成逐阶段 ZIP 大小、SHA256、条目数与导入文件数清单。
- 制作 GitHub 导入包，按 recovery_stages/stageNNN 保留每个阶段的 source、analysis、tools、tests、fixtures、inputs 和 Stage220 packages。
- 排除的只有已单独包含的旧阶段 baseline ZIP、Python 缓存、pytest 缓存和零字节 ZIP 占位项；Stage220 组合测试 ZIP 保留。
- 提供安全导入脚本：不删除文件、同哈希跳过、不同内容冲突默认拒绝覆盖。

## 尚需完成的 GitHub 写入

当前连接的 GitHub 文件写入接口接受 UTF-8 文本内容，不能把本地 65 MB 目录树直接作为二进制上传源。因此，本次先提交本核查报告、阶段 ZIP 注册表、Stage221 教程与最终合并规则；完整 976 个阶段文件由导入包和脚本在本机 Git checkout 中写入，再由已授权 Git 客户端提交推送。这一步完成前，不应声称 Stage206–221 全部资源已经实际存在于 GitHub。

导入包：DDZ_Stage206_221_GitHub_Import.zip（随当前对话提供）。
