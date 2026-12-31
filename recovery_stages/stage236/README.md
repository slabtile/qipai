# DDZ Stage236 — 模块 72595（`C` 命名空间：RelationRoomKey 编解码/规范化 + RelationRoomInviteInfo 解码器）Kit

本 kit 为 Stage236 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–235 原始资料**的前提下，还原模块 72595（abs 3443236..3445267，2,031B，导出 `{F4, ms, si, u5}`）——
即 Stage235 唯一未展开根 `RelationRoomInfo.RelationRoomKey` 所指的 `C` 命名空间（`C.u5`/`C.si`/`C.F4`），并补上其导出的 `RelationRoomInviteInfo` 解码器 `ms`。

- **模块 72595 全量切片（2,031B）** + 5 个连续函数切片（1,944B，`node --check` 全过）：
  `C`(86B，默认构造器) → `y`（导出 `u5`，RelationRoomKey 编码器，325B）→ `G`（导出 `si`，解码器，513B）→ `D`（导出 `F4`，规范化器，263B）→ `b`（导出 `ms`，RelationRoomInviteInfo 解码器，757B）。
- **RelationRoomKey 6 字段**（`Stage236_RelationRoomKey_Fields.csv`）：`CreateUin`(8,uint32)、`ServerId`(16,int32)、`RoomId`(24,int32)、`TableId`(32,int32)、`CreateTs`(40,uint32)、`CreateSeq`(48,uint32)；
  编码器 `y`/解码器 `G`/规范化器 `D` 字段逐一一致（6/6 match），构造器 `C` 与规范化器默认 0。
- **RelationRoomInviteInfo 解码器 `ms`（`b`）8 字段**（`Stage236_RelationRoomInviteInfo_Fields.csv`）：`RelationRoomKey`(10, message→`G`/si)、`SceneId`(16,int32)、`InviteSrc`(24,int32)、`NickLen`(32,int32)、`Nick`(42,bytes)、`HeadUrlLen`(48,int32)、`HeadUrl`(58,bytes)、`RoomNumber`(64,int32)；
  唯一消费点：模块 22036 解码器 `Ze`（3228934..3229729）字段 4 tag 34 `re.RelationRoomInviteInfo=(0,y.ms)(O,O.uint32())`（abs 3229462）。
- **闭合 Stage235 未展开根（`Stage236_Deep_Nested_Extension.csv`，12 行）**：`RelationRoomInfo.RelationRoomKey` 根 0→6 行（depth 2）+
  `SvrSocailTeamInfo.Relation.RelationRoomKey` 6 行（depth 3）；编码 `u5`/解码 `si` 12/12 match；嵌套双表 192 → **204 行**，根展开 30/31 → **31/31**（unresolved 0）。
- **事实（`Stage236_Field_Facts.csv`，F-01..F-10）**：模块/函数字节；6 字段；6/6；8 字段；ms 消费点；12 行闭合；204 行/31 根；6 切片/3,975B；导入者（65333/22036/bootstrap）；跨阶段闭合。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage236_Source_Index.csv`），不是原作者工程源码。
> 表为静态派生分析产物；嵌套扩展为静态编解码文本解析，未在运行时观测。

## 目录结构

```
analysis/stage236/   Stage236_Progress_Report.md / Stage236_Source_Index.csv / Stage236_C_Namespace_Functions.csv
                     Stage236_RelationRoomKey_Fields.csv / Stage236_RelationRoomInviteInfo_Fields.csv
                     Stage236_Deep_Nested_Extension.csv / Stage236_Field_Facts.csv
                     Stage236_Machine_Summary.json / Stage236_Test_Results.json
restored/modules/    module_72595_RelationRoomKey.module.js
restored/functions/codec/  5 个 72595_*.function.js（C / y(u5) / G(si) / D(F4) / b(ms)）
inputs/              Stage236_Input_Sources.json
tools/               stage236_restore.py、test_stage236_tools.py
```

## 工具用法

```bash
python tools/stage236_restore.py
python tools/test_stage236_tools.py --out analysis/stage236/Stage236_Test_Results.json
```

## 关键数字

- 还原 **6 个切片 / 3,975 字节**：模块 2,031B + 5 个函数 1,944B；全部 `node --check` 通过（模块切片以 `const __M = {…};` 包装校验）。
- 表：C 函数 5 行 + RelationRoomKey 字段 6 行 + RelationRoomInviteInfo 字段 8 行 + 深层嵌套扩展 12 行 + 事实 10 行。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、5 函数、RelationRoomKey 6 字段、InviteInfo 8 字段、12 行扩展、事实与摘要、旧阶段哨兵未变）。
