# DDZ Stage224 — AsyncLoad 关联源码还原 Kit（监听器 / CardWidgetResLoadTasks / Newbie 3713 / SetLoadDefs 调用方追踪）

本 kit 为 Stage224 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220/221/222/223 原始资料**的前提下，
对 Stage222/Stage223 已锁定的 AsyncLoad 动态事件（3713 / 109076）消费者链路做**源码级还原**：
按原始偏移切片恢复相关 webpack 模块、16 个 `109076` 监听器方法、3713 门控回调、`CardWidgetResLoadTasks`
任务实现与依赖、Newbie `g.w.U(3713)` 发射点，并对 `SetLoadDefs` 调用方做静态全树追踪（结论：JS/wasm 无字面量调用点）。

> **安全声明**
> - 仅读取本地已解包的 482 包副本（`scratch/stage223_p1/extracted`）与基线文件；未连接设备、未部署 LSPosed。
> - `_-1565087784_482.wxapkg` SHA-256 仍为 `49ee32230a578ee155ecdd28cc48ed0304931c46dc224d8aa3675784bc9477b3`。
> - 还原文件均为**未美化的原始 minified JS 精确切片**（偏移 + SHA-256 可复核），不是原作者工程源码。

## 目录结构

```
analysis/stage224/   进度报告、源码索引 CSV、监听器映射 CSV、SetLoadDefs 调用方追踪 CSV、机器汇总、自测结果
restored/            还原出的原始源码切片（modules/ methods/ listeners/ newbie/）
inputs/              输入来源与哈希清单
tools/               stage224_restore.py（切片还原）、test_stage224_tools.py（9 项自测）
```

## 工具用法

```bash
python tools/stage224_restore.py
python tools/test_stage224_tools.py --out analysis/stage224/Stage224_Test_Results.json
```

## 关键结果

- 还原 **32 个切片文件 / 25,396 字节**：模块 10、方法 5、109076 监听器 16、Newbie 发射点摘录 1。
- 16 个 `109076` 监听器全部还原为精确方法切片；参数标识符均未在方法体内引用（静态“忽略 payload”）。
- `CardWidgetResLoadTasks` 位于 module 11670：`loadTask` 依次 `yield 91779(CardResLoader).Init()` 与 `43751(DDZPool).AsyncInit()`；
  由 module 144 `LoadTask(d,c)` 调度，并受 `IsResLoadFinish(def)` / `WaitForLoadComplete` 门控。
- 3713：核心包 0 个 `onEvent(3713`；Newbie 包 `CtrlNewbieAndBackflow.TTc()` 在活动下线时 `g.w.U(3713)`（txHappy 全局总线，独立于网络 3713）。
- `SetLoadDefs`：全部 49 个 JS 文件中仅 1 次字面量（module 144 定义本身），调用点 0；`wasmcode.wasm` 中 0 次；
  `t(144)` 仅模块 86939（`new m.h` 创建 `m_asyncLoadMgr`）与 21920（副作用 require）→ 调用方不在 JS/wasm 字面量中，保持未定位（证据 D）。
- 自测 **9/9 通过**（输入哈希、确定性重跑、偏移精确还原、Node 语法校验、监听器结构、任务闭包、3713 发射、调用方追踪、旧阶段哨兵未变）。
