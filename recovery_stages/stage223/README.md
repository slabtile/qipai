# DDZ Stage223 — AsyncLoad 动态事件语义与消费者深度还原 Kit

本 kit 为 Stage223 交付物：只读复用 Stage222 真实运行时采集（`runtime_p3/DDZ_Stage222_P3_Real_Capture.json`）、
Stage221 191 行交叉表、Stage218 191 行覆盖表与 47 个 wxapkg 解包副本，深度还原 3713 / 109076
两个 AsyncLoad 依赖事件的静态生产者/消费者、动态生成 ID（331049 / 331048）、34 个资源定义与门控关系。

> **安全声明**
> - 本阶段未修改手机小游戏包、未重新部署 LSPosed 模块、未覆盖 Stage220/Stage221/Stage222 原始资料与 fixtures。
> - 手机侧保持 Stage222 结束状态：LSPosed 观测模块已卸载、微信已 force-stop、设备生成 JSON 已删除、SELinux Enforcing。
> - `_-1565087784_482.wxapkg` SHA-256 仍为 `49ee32230a578ee155ecdd28cc48ed0304931c46dc224d8aa3675784bc9477b3`。
> - 所有分析仅读取本地文件；不包含 Hook 调试模块源码，不混入生产源码。

## 目录结构

```
analysis/stage223/     交付 CSV/Mermaid/报告/测试结果/机器汇总
inputs/                输入来源清单（路径、哈希、安全声明）
tools/                 只读分析库、行构建器、分析脚本、报告生成器、自测
```

## 主要交付物（analysis/stage223/）

- `Stage223_Progress_Report.md` — 阶段报告（任务1–5、A/B/C/D 证据、自测、归档状态、加权进度）
- `Stage223_Event_3713_Trace.csv` — 3713 生产者/消费者/331049 映射/门控/清理/语义未决追踪（12 行）
- `Stage223_Event_109076_Trace.csv` — 109076 生产者/GameEvent 参数/16 监听器/331048 映射追踪（25 行）
- `Stage223_AsyncLoad_Event_Relations.csv` — 事件→生成事件→门控→资源/监听器关系（90 行）
- `Stage223_Static_Runtime_Crosswalk.csv` — Stage211–222 + Stage223 静态/运行时交叉（13 行）
- `Stage223_Unresolved_Items.csv` — 未决项（193 行：183 PurePB 无监听/无门控 + 10 专项未决）
- `Stage223_Event_Flow.mmd` — Mermaid 动态事件关系图
- `Stage223_Test_Results.json` — 自测结果（11 项）
- `Stage223_Machine_Summary.json` — 机器可读汇总（附加）

## 工具用法

```bash
# 生成交付物（只读输入；默认路径见 tools/stage223_lib.py）
python tools/analyze_stage223.py --out analysis/stage223

# 重复自测（输出 11 项结果；不会改动 Stage222 原始数据）
python tools/test_stage223_tools.py --out analysis/stage223/Stage223_Test_Results.json
```

## 关键结论摘要

- **3713**：PurePB 网络事件（module 31633，12 字段），全树 0 个静态 Framework ECenter 监听器；被 AsyncLoad 动态分配
  生成事件 **331049**（34 个资源，prefab 23/view 10/task 1），唯一消费者是异步资源门控回调（`PauseForever(144)` /
  `WaitForLoadComplete` / `Resume(144)`）。另在 NewbieAndBackflow 包发现独立全局总线 `g.w.U(3713)`（`GameGlobal.txHappy.w`），
  无监听器，不得与网络 3713 合并。业务语义未确认（D）。
- **109076**：本地内部 TSDK/房间事件（`OnRoomNotify` EventID=5 → `OnGameStart` → `OnGameSvrMsg(109076, GameEvent)`），
  也可由本地模拟器 `NotifySimpleRoomEvent(5)` 产生；不在 191 PurePB schema 内；payload 为 `GameEvent` 7 字段结构；
  16 个静态监听器（4 service/2 controller/10 view，14 模块）全部忽略 payload；动态生成 **331048**（同 34 个资源门控）。
- **证据边界**：Stage222 P3 仅真实捕获 `SetLoadDefs` 注册瞬间（`data_origin=wechat_runtime`，validator 全通过），
  证明 `T=[109076,3713]`、生成 ID 与 34 资源列表；**不证明**实际事件派发、监听执行、payload 内容或门控暂停/恢复。
