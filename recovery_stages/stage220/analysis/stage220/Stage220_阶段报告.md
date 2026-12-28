# Stage220 阶段报告：AsyncLoadEventHook 宿主参数运行时采集

## 本阶段目标

Stage219 已确认 `AsyncLoadEventHook` 的异步资源门控会使用宿主注入的 `dependentOnEvents` 列表、事件 ID 起止范围及资源定义建立原事件到内部生成事件的映射，但这些值不是静态 WXAPKG 常量，JS 包中无法直接恢复。本阶段为 `ModuleInGameBase` 添加只读采集钩子，在 `SetLoadDefs` 完成 `AsyncLoadEventHook.init()` 后导出实际参数和生成映射。

## 采集内容

采集文件：`wx.env.USER_DATA_PATH/DDZ_Stage220_AsyncLoadEventHook_Capture.json`

JSON 内容包括：

- `async_load_mode`：是否启用异步资源加载模式；
- `event_id_begin` / `event_id_end`：宿主提供的内部事件 ID 区间；
- `dependent_on_events_parameter`：`SetLoadDefs` 收到的依赖原事件 ID 列表；
- `async_load_definitions`：视图、Prefab、Task 定义摘要及各定义自己的依赖事件；
- `generated_split_map`：Hook 初始化后 `m_map` 中原事件 ID、生成事件 ID、资源数量和资源摘要。

采集逻辑只读取参数和 Hook 映射，不修改游戏状态，不替换原事件参数，也不改变资源加载队列；整个写文件过程位于 `try/catch` 中，失败时只记录警告，不阻断原流程。

## 打包与变更范围

- 输入基线：Stage205 的配置 810 采集测试 ZIP；
- 本阶段目标包：`general/_-1565087784_481.wxapkg`；
- 目标模块：`src/Unity/ModuleInGameBase/game.js`；
- 只向该 WXAPKG 的唯一内部文件插入 Stage220 钩子；
- 保留 Stage204 的 `GameBase` 配置 810 采集钩子；
- 与原始 `ddz.zip` 逐包比较后，仅两个 WXAPKG 不同：
  - `general/_-1565087784_481.wxapkg`：新增 Stage220 Hook；
  - `general/_1252569603_481.wxapkg`：保留 Stage204 配置 810 Hook；
- 其余 49 个 WXAPKG 与原始 `ddz.zip` 完全字节一致；
- 原始 `ddz.zip` 未被覆盖或修改。

原始 `ddz.zip` SHA256：`d21615a3624d20e254e40fc7647a2a8b3d3d6bded404c461c0387bfb7d1c2885`

测试 ZIP SHA256：`eed4712e5e771e96bfceb3b7a0658fc774cb3aa85472a23cd75935aac6784b47`

直接目标 WXAPKG SHA256：`e934aa868218a394375ee384ebebb7a1d049b2be244184724496a1bfcaf4f8f5`

## 验证结果

- Stage220 注入点唯一命中：1 处；
- Patcher / Repacker Python `py_compile`：通过；
- 修改后 `ModuleInGameBase/game.js`：Node `--check` 通过；
- 采集逻辑合成测试：通过；模拟 3 个资源定义、2 个依赖事件、2 条生成 split 映射，并校验 JSON 输出路径和结构；
- 51 个 WXAPKG 均通过 WXAPKG 索引解析；
- 输出 ZIP CRC：通过；
- 外层 ZIP 成员顺序和成员名：与输入包一致；
- 相对 Stage205 输入，仅本阶段目标 WXAPKG 改变；
- 相对原始 `ddz.zip`，仅 Stage204 + Stage220 两个指定 WXAPKG 改变；
- 49 个其它 WXAPKG：逐字节一致。

## 运行时状态与设备步骤

**本阶段没有在微信客户端实际执行采集。** 当前合成测试只验证采集器的写入路径、JSON 结构和字段序列化；它不证明目标设备上已经取得宿主实际传入的列表和区间。

设备测试建议：

1. 保留原始 `ddz.zip` 和目标目录中原始 WXAPKG 的独立备份；不要用测试 ZIP 覆盖唯一原始资料。
2. 在可恢复的测试副本/缓存环境中使用本阶段测试包；如果无法确保可回滚，先不要替换正式缓存。
3. 启动微信小游戏并进入会触发异步资源定义加载的页面/对局，让 `SetLoadDefs` 正常执行。
4. 从小游戏的 `wx.env.USER_DATA_PATH` 导出：
   - `DDZ_Stage220_AsyncLoadEventHook_Capture.json`；
   - `GameDecorationNewCfg_H5_810.json`；
   - `GameDecorationNewCfg_H5_810.capture.json`。
5. 上传 JSON 后，下一阶段即可用真实 `dependentOnEvents`、事件区间和 split map 与 191 个 PurePB schema ID 交叉核对，确认哪些此前没有静态直接 listener 的事件由宿主异步资源门控生成内部监听。

## 未完成项

- 未取得真实微信设备生成的 Stage220 JSON；宿主实参、事件范围与 split map 仍未知。
- Stage204 的配置 810 也仍需设备运行后导出，特殊语音包 `32014156` 的动态 PackageFileName、DownloadUrl 和 EffectFiles 尚未恢复。
- 191 个 PurePB 事件中，184 个尚未找到静态直接网络 listener；Stage220 采集数据可能解释其中资源门控分支，但不能提前认定。
- Legacy Value 内层 schema 的 2,439 个字段尚未找到直接字段读取消费者；这不等于无用途。
- 部分 Bundle、音频资源及网络运行时行为仍需真实运行数据验证。

## 总体进度估算

**98.0%**（工程范围加权的静态还原估算。本阶段新增的是运行时采集工具与测试包，不是已取得运行时数据，因此不据此提高百分比；该数值不是字节级源码恢复率、运行时等价率或最终交付率）。
