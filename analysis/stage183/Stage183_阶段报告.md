# Stage183 阶段报告：插件 index.js 内部 webpack 模块表解析

## 输入与方法
- 基线：Stage182 已拆分的 110 个外层 define 模块。
- 对四个插件的 `index.js` define 模块使用 TypeScript JavaScript AST，定位内部数字键函数表，提取函数源码边界和第三参数 require 别名。
- 本阶段识别的是 webpack 内部模块函数，不将其与外层 define 模块混为一类。

## 解析结果
- 共识别并拆出 **109 个内部 webpack 模块函数**：
  - `wxa804f88ab7500362`：7 个，10 条数字模块 require。
  - `wxe5a48f1ed5f544b7`：85 个，258 条。
  - `wxda43d86614939198`：2 个，1 条。
  - `wxaed5ace05d92b218`：15 个，28 条。
- 共提取 **297 条数字模块依赖边**，297/297 均指向同一插件内部已识别的模块 ID；本次模块表范围内未发现悬空目标。
- 109 个函数源码片段已在工作目录拆出；每个片段保留原始 function expression，并记录其在 index.js 模块内的相对起止偏移。
- 已准备可复用的 Node/TypeScript AST 提取脚本，后续可从插件聚合包重建模块文件与依赖图。

## GitHub 新增
- `mini_game/plugins/<AppID>/webpack_modules/<ModuleID>.function.js`：109 个内部模块函数。
- `analysis/stage183/DDZ_Plugin_Webpack_Module_Inventory.json`
- `analysis/stage183/DDZ_Plugin_Webpack_Module_Graph.json`
- `analysis/stage183/Stage183_阶段报告.md`
- `tools/wxapkg/extract_plugin_webpack_modules.js`

## 限制
- 这些是 webpack 打包后的模块函数，不是原始 TypeScript/ESM 源文件；原始文件名、注释、类型信息和 source map 尚未恢复。
- 依赖边只统计模块函数第三参数的数字调用；动态访问、运行时注册和平台 API 仍需另外分析。
- 插件聚合 JS 工作副本可能经过文本通道空白规范化，原始字节仍以 `ddz.zip` 为准。
- 尚未做微信运行时插件加载和 API 行为验收。

## 进度
- 4 个插件 index.js 内部数字模块表解析：100%（109/109）。
- 数字模块依赖边提取：100%（297/297）。
- 总体工程进度维持 96%（工程范围加权估算；不是运行时等价率、原生代码等价率或交付完成率）。

## 未完成事项
1. 从主包配置和业务代码中找出四个插件的真实 API 调用方及初始化顺序。
2. 解析插件对微信平台 API、native bridge 和其他插件的依赖。
3. 尝试匹配 source map、构建清单或源码仓库，恢复模块原始文件名和类型信息。
4. 继续恢复主包/普通分包的 webpack、Cocos、Unity/WASM 模块边界。

## 下一阶段
反向分析主包和分包对插件 API 的调用点，建立插件 provider、导出 API、调用方和初始化顺序的闭环。
