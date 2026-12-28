# Stage221 阶段报告：AsyncLoadEventHook 与 PurePB 事件自动交叉分析

## 目标

Stage220 已提供实际采集 `AsyncLoadEventHook.SetLoadDefs()` 宿主参数的运行时测试钩子。本阶段补齐离线分析器，使采集 JSON 到手后能自动与 Stage218 的 191 个 PurePB 事件索引做交叉匹配，而不再人工查看事件列表。

## 已实现工具

`tools/analyze_stage220_async_load_capture.py`

输入：
- `DDZ_Stage220_AsyncLoadEventHook_Capture.json`（微信设备实际导出的 Stage220 JSON）；
- `DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv`（191 个 PurePB schema / 静态网络 listener 基线）。

输出：
- `DDZ_Stage221_PurePB_AsyncLoad_Gate_Crosswalk.csv`：191 个事件逐项列出静态 listener、全局 `dependentOnEvents` 命中、资源定义依赖命中、split map source 命中、内部生成事件 ID 和最终分类；
- `DDZ_Stage221_Machine_Summary.json`：事件覆盖统计、生成 ID 区间校验、重复 split source、非 PurePB 事件 ID 列表。

运行方式：

```bash
python analyze_stage220_async_load_capture.py \
  --capture-json DDZ_Stage220_AsyncLoadEventHook_Capture.json \
  --coverage-csv DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv \
  --out-dir stage221_output
```

## 分类规则

- `static_listener_only`：已有静态网络总线 listener，但采集结果未显示异步门控依赖；
- `static_listener_and_async_gate`：既有静态 listener，又被宿主依赖事件/资源定义/split map 命中；
- `async_gate_only_no_static_business_listener`：被异步资源门控命中，但静态包中没有直接业务 listener；这只能证明资源门控参与，不能证明业务 payload 被读取；
- `no_static_or_captured_async_gate_evidence`：静态直接 listener 和当前采集的异步门控均未命中。

分析器将事件 ID 统一解析为整数，兼容整数及数字字符串；非法/非数字值不会伪造匹配。会检查生成事件 ID 是否位于捕获区间内，并保留不属于 191 个 PurePB schema 的宿主依赖事件清单。

## 验证

使用合成 fixture（明确不是微信运行时数据）覆盖三类关键情形：

1. 3501：静态网络 listener + 异步门控同时命中；
2. 3601：没有静态 listener，但被异步门控命中；
3. 99999：出现在宿主依赖列表，但不属于 191 个 PurePB schema。

测试读取真实 Stage218 的 191 行覆盖基线，最终输出 191 行交叉表；所有断言通过。生成 ID 80001、80002 均位于模拟范围 80000–89999 内。

## 当前真实还原状态

本阶段没有取得实际微信采集 JSON，因此真实统计必须继续沿用 Stage218/219 基线：
- PurePB schema：191 个；
- 有静态直接网络 listener：7 个；
- 没有静态直接网络 listener：184 个；
- Stage220 宿主动态依赖门控的真实覆盖数：未知。

合成 fixture 的 3501、3601、99999 及 80000 区间不得当作实际游戏协议 ID 或真实宿主参数。

## 未完成事项

- 等待用户从微信 `wx.env.USER_DATA_PATH` 导出 `DDZ_Stage220_AsyncLoadEventHook_Capture.json`；
- 用真实采集值确认 184 个静态未命中 PurePB 事件中有多少进入 AsyncLoadEventHook；
- 对命中的事件继续从 generated split ID 找 listener callback，并追踪是否只用于资源解锁，还是存在业务 payload 消费；
- Stage204 `GameDecorationNewCfg_H5_810.json` 仍需运行时导出；
- Legacy Value 的 2,439 个未直接读取内层字段以及缺失的动态 Bundle/音频资源仍需继续追踪。

## 总体进度估算

**98.0%**（工程范围加权静态还原估算。本阶段主要完成采集数据处理能力，未获得新运行时资料，因此不提高进度百分比；不是字节级源码恢复率、运行时等价率或最终交付率）。
