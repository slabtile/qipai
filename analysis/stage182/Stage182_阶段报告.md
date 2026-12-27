# Stage182 阶段报告：4 个微信插件 define 模块拆分与静态依赖索引

## 输入与边界
- 基线：Stage181 完成的 51 个 WXAPKG / 147 个成员覆盖审计。
- 输入：仓库 `mini_game/plugins/<AppID>/plugin.js` 四个插件聚合包；原始 WXAPKG 仍是字节级权威来源。
- 本阶段拆分的是聚合包外层 `define()` 模块，不把 `index.js` 内部 webpack 数字模块误称为已全部拆开。

## 拆分结果
- 共拆出 **110 个 define 模块**，每个模块块都以 `});` 闭合。
- 分布：wxa804f88ab7500362 4 个；wxe5a48f1ed5f544b7 31 个；wxda43d86614939198 36 个；wxaed5ace05d92b218 39 个。
- 每个插件均定位到 `__plugin__/<AppID>/index.js` 入口；根包装模块将导出转发到该入口。
- 静态字符串 `require()` 共 146 条（按模块计）；依赖图包含 146 条带目标路径的边，其中 146 条解析到同一插件的 define 模块，0 条为尚未解析的本地候选。
- Babel runtime helper 的相对依赖已按模块目录归一化；不确定的 request 保留原样。

## 新增文件
- `mini_game/plugins/<AppID>/modules/*.define.js`：110 个按模块边界拆分的 define 包装块。
- `analysis/stage182/DDZ_Plugin_Define_Module_Inventory.json`：模块 ID、路径、长度、require 列表和依赖状态。
- `analysis/stage182/DDZ_Plugin_Static_Require_Graph.json`：静态依赖边。
- `analysis/stage182/Stage182_阶段报告.md`。

## 限制
- `index.js` 模块内部仍包含 webpack 打包模块表；本阶段未恢复其所有内部模块 ID、原始文件名或 source map。
- 静态字符串 require 图不覆盖动态 require、运行时注册、平台 API 和 native 插件依赖。
- GitHub 中的插件聚合文本副本可能经过换行/空白规范化；需要原始字节时从 `ddz.zip` 重提取。本阶段模块拆分用于可读性与关系分析，不替代原始包。
- 尚未通过微信运行时验证插件加载成功或行为等价。

## 进度
- 插件外层 define 模块拆分：100%（110/110）。
- 静态字符串 require 提取：100%（本次 4 个插件范围）。
- 总体工程进度维持 96%（工程范围加权估算；不是运行时等价率、原生代码等价率或交付完成率）。

## 未完成事项
1. 解析各 `index.js` 内部 webpack 模块表，建立数字模块 ID 到代码片段的映射。
2. 从主包 `app-config.json` 和 `game.js` 提取插件 provider、使用方与初始化顺序。
3. 识别插件暴露 API、外部依赖、平台权限及 native bridge。
4. 对照运行时日志或调用链验证插件加载与业务功能。
5. 继续恢复主包和普通分包中尚未模块化的构建产物。

## 下一阶段
解析四个插件 `index.js` 内部 webpack runtime / module table，恢复内部数字模块清单，再反向匹配主包调用方和插件 API。
