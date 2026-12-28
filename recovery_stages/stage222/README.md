# DDZ Stage222 — AsyncLoadEventHook 运行时无损采集方案研究（Feasibility Kit）

本 kit 为 Stage222 阶段交付物：在不修改手机任何 WXAPKG 的前提下，对
`InGameAsyncLoadUIManager.SetLoadDefs(d,c,g,S,T)` 做只读运行时观测的静态可行性研究、
采集字段定义、候选注入点证据、最小化验证方案、风险与回退方案，以及配套离线工具。
用户授权后已在真机完成最小验证 P0–P3，真实采集证据见 `analysis/stage222/runtime_p3/`。

> **重要声明**
> - 静态研究阶段未改动手机文件、`.zstd`、缓存或 SELinux；授权后的 P1–P3 仅临时安装最小 LSPosed 模块
>   `ddz.stage222.observer`（作用域仅 `com.tencent.mm`），完成后已卸载模块、force-stop 微信并删除设备
>   生成的 `DDZ_Stage222_*.json`；`_-1565087784_482.wxapkg` 哈希始终未变。
> - 真机验证结果：首选方案 `lsposed_java_v8_prelude_wrapper` 已验证可用，P3 真实采集 1 条
>   （`observer.technique_verified=true`，validator 0 错误，Stage221 交叉命中事件 `3713`）。
>   备选 Frida / DevTools Inspector 方案仍未验证。
> - `fixtures/` 下全部为**人工合成**数据（`data_origin="synthetic_fixture"`、`synthetic=true`、
>   `observer.technique_verified=false`），不是真实微信运行时采集结果；真实数据仅位于 `runtime_p3/`。
> - 旧阶段资料（Stage220 / Stage221）未被修改。

## 目录结构

```
analysis/stage222/     报告、调用链图、采集 Schema、静态/运行时证据 JSON、自测结果
analysis/stage222/runtime_p3/  真机 P1–P3 真实证据（采集、validator 导出、Stage221 交叉、日志、模块源码）
fixtures/              合成采集样例（有效 / 重复 / 第二次调用 / 无效）与校验输出
fixtures/output/       validator 输出（去重导出、校验报告）与 Stage221 兼容性实测输出
inputs/                输入来源清单（路径与哈希；大文件不复制进 kit）
tools/                 静态证据提取、APK 运行时证据扫描、采集校验/去重、自测
```

## 主要文档

- `analysis/stage222/Stage222_阶段报告.md` — Stage222 技术可行性报告（含字段定义、候选注入点、最小验证方案与真机 P0–P3 结果、风险与回退、进度估算）
- `analysis/stage222/Stage222_Call_Chain_Diagram.md` — 运行时调用链图（宿主侧 + 游戏 JS 侧）
- `analysis/stage222/Stage222_Capture_Schema.json` — 采集记录 JSON Schema（Stage221 分析器兼容）
- `analysis/stage222/runtime_p3/Stage222_P3_Verification_Results.json` — 真机验证结果机器汇总

## 工具用法

```bash
# 1) 静态证据提取（只读，不写 wxapkg 目录）
python tools/extract_stage222_js_evidence.py \
  --packages-dir <phone482 目录> \
  --wasm-file <wasmcode.wasm> \
  --out analysis/stage222/Stage222_Static_Evidence.json \
  --out-manifest analysis/stage222/Stage222_Phone482_Manifest.json

# 2) 微信 APK 运行时证据扫描（纯标准库，只读 zip）
python tools/scan_stage222_wechat_runtime.py \
  --apk <base.apk> \
  --lsposed-db-dir <modules_config.db 副本目录> \
  --out analysis/stage222/Stage222_Runtime_Evidence.json

# 3) 采集校验 / 去重导出（合成样例）
python tools/stage222_capture_validator.py \
  --input fixtures/Stage222_Synthetic_Capture.json \
          fixtures/Stage222_Synthetic_Capture_Duplicate.json \
          fixtures/Stage222_Synthetic_Capture_SecondCall.json \
  --out-export fixtures/output/Stage222_Synthetic_Dedup_Export.json \
  --out-report fixtures/output/Stage222_Synthetic_Validation_Report.json

# 4) 自测（15 项）
python tools/test_stage222_tools.py --out analysis/stage222/Stage222_Test_Results.json
```

## 真机采集数据接入方式（已于 2026-12-28 完成 P1–P3）

1. 授权后在真机完成报告第 4 节最小验证 P0–P3，从设备 `wx.env.USER_DATA_PATH` 拉取
   `DDZ_Stage222_AsyncLoadEventHook_Capture.json`（原始副本 `runtime_p3/DDZ_Stage222_P3_Real_Capture_raw_device.json`）；
2. 运行 `tools/stage222_capture_validator.py --input runtime_p3/DDZ_Stage222_P3_Real_Capture.json --out-export runtime_p3/DDZ_Stage222_P3_Real_Dedup_Export.json --out-report runtime_p3/DDZ_Stage222_P3_Real_Validation_Report.json`
   → exit 0，`valid=1 invalid=0 stage221_compatible=1 real_runtime=1`；
3. 用 Stage221 的 `tools/analyze_stage220_async_load_capture.py` 对单条记录副本
   `runtime_p3/DDZ_Stage222_P3_Real_Capture_Stage221_Compat.json` 与 191 个 PurePB 事件交叉分析
   → 输出在 `runtime_p3/stage221_crosswalk/`，命中事件 `3713`（`generated_internal_event_id=331049`），
   `109076` 不在 PurePB schema 内。

> 注意：`run` 前请确认 wxapkg 哈希基线；测试结束后卸载 `ddz.stage222.observer`、force-stop 微信并删除
> 设备 `DDZ_Stage222_*.json`。本仓库中 `runtime_p3/` 为真实数据，`fixtures/` 仅合成样例，勿混用。
