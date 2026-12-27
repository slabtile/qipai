# Stage179 阶段报告：微信小游戏分包核对与插件源码补回

## 基线
- 完整工程基线：资料库中的 `DDZ_Deep_Recovered_Source_Stage123.zip`。
- Stage124 是音频资源专项归档 `DDZ_Audio_Resource_Analysis_Stage124.zip`，不是完整源码工程压缩包。
- 原始输入：仓库/资料库中的 `ddz.zip`，包含 51 个 WXAPKG。

## 本阶段已完成
1. 51/51 个 WXAPKG 解析成功，147 个包内成员，0 个结构错误。
2. 51/51 个原始 WXAPKG 与 Stage123 `original_packages/` 中的文件 SHA-256 一致。
3. 147 个成员中，138 个与 Stage123 `mini_game/` 下的源码/压缩源码逐字节匹配；另外 9 个成员是 Stage123 源码树中没有单独展开的插件文件：4 个 `plugin.json`、4 个聚合 `plugin.js`、1 个 LICENSE。
4. 识别出 4 个插件 AppID：`wxa804f88ab7500362`、`wxe5a48f1ed5d92b218`、`wxda43d86614939198`、`wxe5a48f1ed5f544b7`。更正：第三方插件标识均以包内 `define("__plugin__/...")` 为准，详见 Package Inventory。
5. 4 个聚合 `plugin.js` 共识别到 110 个 `define()` 模块定义（4、31、36、39），下一阶段可据此拆分模块并恢复依赖图。
6. 新增可复用 WXAPKG 解析/安全提取器，记录每个成员的 offset、size、SHA-256 与 Stage123 对应路径。

## 本阶段提交内容
- `tools/wxapkg/extract_wxapkg.py`
- `analysis/stage179/DDZ_Stage179_WXAPKG_Extraction_QA.json`
- `analysis/stage179/DDZ_WXAPKG_Package_Inventory.json`
- `analysis/stage179/DDZ_WXAPKG_Member_Inventory.json`
- `analysis/stage179/Stage179_阶段报告.md`
- `mini_game/plugins/<AppID>/` 下的 9 个插件成员工作副本。

说明：原始 WXAPKG 仍是字节级权威来源，哈希以 Member Inventory 为准；文本通道可能规范化换行/空白，故插件聚合 JS 的精确原始字节始终可从 `ddz.zip` 重提取，不以工作副本替代原包。

## 进度
- WXAPKG 解析：100%（51/51）。
- 分包成员与完整基线核对：100%（147/147）。
- 插件成员识别与工作副本补回：100%（9/9）。
- 总体工程进度暂维持 94.7%（沿用 Stage123 工程范围加权估算；不是运行时等价率、原生代码等价率或交付完成率）。

## 未完成事项
1. 拆分 4 个插件聚合 JS 的 110 个 define 模块，提取模块名、静态 require 依赖、入口与外部调用方。
2. 建立主包、普通分包、插件之间的加载/依赖关系。
3. 核对 app-config、game.js、workers.js、subContext.js 和 Unity/WASM 桥接的运行时入口。
4. 继续恢复 Unity AssetBundle、Addressables、音频和动态资源对象级映射。
5. 对压缩构建产物做可读化与模块化恢复，明确区分原始代码和重建代码。

## 下一阶段
优先拆解 4 个插件的 define 模块并建立依赖图，然后与主包配置及调用点交叉验证，推进主包—分包—插件加载闭环。
