# Stage123 基线与后续阶段最终源码组装规则

## 已核验的 Stage123 基线

资料库中的 DDZ_Deep_Recovered_Source_Stage123.zip 当前版本 2，文件大小 61,833,038 bytes，ZIP 5739 个成员，CRC 检查通过。SHA-256：

9675f0a07a0117b09adfbc82f94dfea6cc456128d16448230af3d914600921b8

此 SHA 与资料库中的 DDZ_Deep_Recovered_Source_Stage123.zip.sha256 sidecar 完全一致。最终组装前仍需再次读取当前最新版本并重算 SHA，防止资料库文件更新。

## 组装流程

1. 读取并解压最新 Stage123 完整源码 ZIP 到临时工作目录；保留原始 ZIP 不做修改。
2. 克隆 GitHub slabtile/qipai，读取 recovery_stages 下的 Stage206 之后新增文件与历史 analysis/source 索引。
3. 建立来源映射：文件路径、SHA256、来源阶段、原始 WXAPKG/module id、源偏移、用途、测试状态。
4. 对新增源码按模块/路径映射叠加；同路径不同内容时先判断是否为更新、平行提取版本或仅分析片段，禁止按阶段号盲目覆盖。
5. 将源码文件与 analysis、tools、tests、fixtures、logs、test packages 分层。验证/测试文件不能直接并入运行源码。
6. 跑完整语法检查、现有测试和重复文件/冲突检查；输出差异清单、未解决映射、完整文件清单及 SHA256。
7. 生成最终完整源码 ZIP，并另附机器摘要与哈希文件。只有全部来源校验通过后，才将其标记为最终基线。

## 必须保留的边界

Stage206 之后的大部分内容是对 WXAPKG 转译 JavaScript 的逆向提取与验证，不等于恢复出原作者的 TypeScript/C++/Unity 工程。最终产物必须保留“原始提取源码”“归一化模块”“静态分析证据”“合成测试/运行时测试”的来源标签，不得混称为原始工程源码。
