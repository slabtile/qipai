# Stage206–221 阶段资源导入 GitHub

## 为什么需要导入包

截至本导入记录，GitHub main 只提交了 Stage211 的报告和两个索引文件；Stage206–210、Stage212–221 的完整提取资源没有同步进仓库。之前阶段 ZIP 虽然生成并可下载，但“生成 ZIP”不等于“已经提交 GitHub”。本导入包用于把这些阶段的唯一资源按阶段目录放进仓库。

## 导入包结构

所有阶段文件统一放在：

    recovery_stages/stage206/
    recovery_stages/stage207/
    ...
    recovery_stages/stage221/

保留原阶段内的 source、analysis、tools、tests、fixtures、inputs、packages 结构。排除的只有已单独提供的前阶段完整 baselines ZIP、Python __pycache__/pyc、pytest cache 和零字节 ZIP 占位项。Stage220 的组合测试 ZIP 保留。

## Windows 导入步骤

1. 下载并解压 DDZ_Stage206_221_GitHub_Import.zip。
2. 克隆仓库：git clone https://github.com/slabtile/qipai.git
3. 在导入包目录执行：

    py -3 sync_stage_resources_to_repo.py --repo-root D:\你的路径\qipai --dry-run

4. 检查 dry-run 输出没有冲突后，执行实际导入：

    py -3 sync_stage_resources_to_repo.py --repo-root D:\你的路径\qipai

5. 在仓库目录检查：

    git status --short

6. 只添加此次导入目录与说明文件，再提交推送：

    git add recovery_stages docs
    git commit -m "Add recovered stage resources 206-221"
    git push origin main

脚本不会删除任何文件；同哈希文件会跳过；不同内容的同路径文件默认拒绝覆盖。只有审查冲突、确认应替换后，才使用 --overwrite。

## 最终源码合并原则

Stage123 完整源码 ZIP 作为已核验基线；GitHub recovery_stages 中的后续阶段文件作为增量证据。最终合并时只将明确属于运行源码/补充模块的文件纳入最终源代码树，analysis、测试夹具、验证日志、重复 baselines 和测试用 WXAPKG 应分别留在分析/测试目录，不得混入可运行源码。每次覆盖都必须先比较 SHA256 并记录来源阶段。
