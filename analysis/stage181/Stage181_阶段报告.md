# Stage181 阶段报告：完整分包基线与插件源码树覆盖审计

## 基线与范围
- 完整工程基线：资料库中的 `DDZ_Deep_Recovered_Source_Stage123.zip`。
- 已有 Stage179 为设备 QuickChat/音频 Bundle 对象解析阶段；Stage180 已完成 WXAPKG 主包/分包识别及 QuickChat 源码映射。本阶段在其基础上补做“原始包成员是否真正落入可读源码树”的覆盖审计，不重复其既有解析工作。
- 原始分包来源为已归档的 `ddz.zip`，不重新采集设备、不重复下载资源。

## 实际结果
1. 逐包解析 `ddz.zip` 的 51 个 WXAPKG：51/51 成功，147 个成员，0 个解析错误。
2. 51/51 个 WXAPKG 与 Stage123 `original_packages/` 中同名原始包 SHA-256 一致。
3. 对 147 个包内成员与 Stage123 `mini_game/` 的源码树逐项比对（同时检查原始 JS 与 `.min.js`）：138 个 SHA-256 完全匹配，9 个成员未单独展开到源码树。
4. 这 9 个缺失成员全部属于 4 个插件包：4 个 `plugin.json`、4 个聚合 `plugin.js`、1 个 LICENSE。已补入 `mini_game/plugins/<AppID>/` 工作副本。
5. 4 个插件聚合 JS 识别到 110 个 `define()` 模块定义，分布为 4、31、36、39。AppID 与插件包内容中的 `define("__plugin__/...")` 标识对应。
6. 成员类型：53 JS、35 JSON、49 PNG、2 JPG、1 CUR、4 PLIST、1 BR、2 TXT。

## 本阶段新增产物
- `tools/wxapkg/extract_wxapkg.py`：可复用 WXAPKG 解析与安全提取器。
- `analysis/stage181/DDZ_Stage181_Source_Materialization_QA.json`
- `analysis/stage181/DDZ_WXAPKG_Source_Crosswalk.json`
- `analysis/stage181/Stage181_阶段报告.md`
- `mini_game/plugins/<AppID>/` 下 9 个插件成员工作副本。

## 字节完整性说明
原始 `ddz.zip` 与 Stage123 `original_packages/` 是字节级权威来源；Crosswalk 记录的 SHA-256 来自原始 WXAPKG 成员。插件 JS/许可证的文本工作副本经文本传输，可能发生换行或空白规范化；需要精确原始字节时，应运行提取器从 `ddz.zip` 直接重提取。插件 JSON 工作副本与原成员内容一致。

## 进度
- 51 个 WXAPKG 结构核对：100%。
- 147 个成员源码树覆盖审计：100%。
- 9 个遗漏插件成员识别与工作副本补入：100%。
- 总体工程进度维持 **96%**（沿用 Stage180 工程范围加权估算；不是运行时等价率、原生代码等价率或最终交付完成率）。

## 未完成事项
1. 拆分 110 个插件 define 模块，恢复模块名、require 依赖、入口及主工程调用方。
2. 建立主包、普通分包、插件之间的完整加载顺序和依赖图。
3. 对照 `app-config.json`、`game.js`、`workers.js`、`subContext.js` 和 Unity/WASM 桥接入口，形成可复现启动链。
4. 继续补齐 Unity AssetBundle、Addressables、音频、图片及动态下载资源的对象级引用。
5. 区分原始构建代码、反编译代码、格式化副本和证据不足的推断重建代码。

## 下一阶段
优先拆分 4 个插件中的 110 个 define 模块，生成模块索引与依赖图，再反向追踪主包和各分包对插件接口的调用。
